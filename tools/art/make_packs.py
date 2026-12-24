"""Draws the wrappers of the grocer's goods: maps/hanout/textures/packs.png.

python make_packs.py <project folder>

The names are those of the biscuits and drinks of a Moroccan childhood, as the owner of the project
asked. They belong to their makers. The drawings and the lettering are our own: no logo, mascot or
photo of a real wrapper is copied.
The sheet has 4 columns and 8 rows of 512 x 256. Cells 0 to 11 are biscuits and crisps, 12 to 15
juices (they stand on their left side), 16 to 23 the other goods, 24 to 31 boxes for the shelves.
"""
import math
import pathlib
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = pathlib.Path(sys.argv[1])
OUT = ROOT / "maps/hanout/textures"
OUT.mkdir(parents=True, exist_ok=True)
W, H, K = 1024, 512, 2          # drawn twice as large
rng = random.Random(4)


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


class Cell:
    def __init__(self, a, b, across=False):
        a, b = rgb(a), rgb(b)
        strip = Image.new("RGB", (256, 1))
        strip.putdata([mix(a, b, i / 255) for i in range(256)])
        self.im = strip.resize((W, H)) if across else strip.rotate(-90, expand=True).resize((W, H))
        self.d = ImageDraw.Draw(self.im)

    def layer(self, draw, blur=0, mode=None):
        """Something drawn apart, then put on with its soft edge."""
        top = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw(ImageDraw.Draw(top))
        if blur:
            top = top.filter(ImageFilter.GaussianBlur(blur))
        self.im.paste(top, (0, 0), top)
        self.d = ImageDraw.Draw(self.im)

    def rays(self, x, y, colour, n=18, alpha=60):
        c = (*rgb(colour), alpha)
        self.layer(lambda d: [d.polygon([(x, y), (x + 1400 * math.cos(i * 2 * math.pi / n), y + 1400 * math.sin(i * 2 * math.pi / n)), (x + 1400 * math.cos((i + .5) * 2 * math.pi / n), y + 1400 * math.sin((i + .5) * 2 * math.pi / n))], fill=c) for i in range(n)])

    def band(self, y0, y1, colour, slope=0, line=None):
        self.d.polygon([(0, y0 + slope), (W, y0 - slope), (W, y1 - slope), (0, y1 + slope)], fill=rgb(colour))
        if line:
            for y in (y0, y1):
                self.d.line([(0, y + slope), (W, y - slope)], fill=rgb(line), width=9)

    def swoosh(self, colour, y=330, high=70, thick=150):
        up = [(x, y - high * math.sin(x / W * math.pi * 1.2)) for x in range(0, W + 1, 16)]
        self.d.polygon(up + [(x, y + thick) for x, y in reversed(up)], fill=rgb(colour))

    def shadow(self, box, blur=16, alpha=120):
        self.layer(lambda d: d.ellipse([box[0] + 10, box[1] + 18, box[2] + 10, box[3] + 18], fill=(0, 0, 0, alpha)), blur)

    def biscuit(self, x, y, r, colour="d9a050", kind="round", fill=None, holes=True, turn=0.0):
        """A baked biscuit with its worked edge, lit from above."""
        self.shadow((x - r, y - r, x + r, y + r))
        base = rgb(colour)
        n = 26 if kind == "round" else 0

        def edge(s):
            if kind == "round":
                return [(x + (r * s + r * .035 * (i % 2)) * math.cos(i * math.pi / n), y + (r * s + r * .035 * (i % 2)) * math.sin(i * math.pi / n)) for i in range(2 * n)]
            wide = 1.0 if kind == "square" else 1.75
            pts = []
            for ux, uy, vx, vy in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
                for i in range(12):
                    t, b = i / 12, 1 + .04 * (i % 2)
                    px, py = (ux + (vx - ux) * t) * r * s * wide * b, (uy + (vy - uy) * t) * r * s * .82 * b
                    pts.append((x + px * math.cos(turn) - py * math.sin(turn), y + px * math.sin(turn) + py * math.cos(turn)))
            return pts
        for i in range(14):
            t = i / 13
            self.d.polygon([(px - 3 * t, py - 5 * t) for px, py in edge(1 - t * .22)], fill=mix(mix(base, (90, 45, 10), .45), mix(base, (255, 236, 190), .28), t ** .6))
        if fill:
            for i in range(8):
                t = i / 7
                self.d.polygon([(px - 3, py - 6) for px, py in edge(.66 - t * .1)], fill=mix(mix(rgb(fill), (0, 0, 0), .35), mix(rgb(fill), (255, 255, 255), .12), t))
        elif holes:
            for a, k in [(0, 0)] + [(j * math.pi / 3, .38) for j in range(6)] + [(j * math.pi / 5 + .2, .66) for j in range(10)]:
                px, py = x + r * k * math.cos(a) - 3, y + r * k * math.sin(a) * (1 if kind == "round" else .8) - 5
                self.d.ellipse([px - r * .035, py - r * .03, px + r * .035, py + r * .04], fill=mix(base, (70, 35, 5), .65))

    def sandwich(self, x, y, r, top="b9793a", cream="5a2a16", kind="round"):
        for i, c in ((3, top), (2, cream), (1, cream), (0, top)):
            self.biscuit(x, y + i * r * .13, r * (1 if c == top else .93), c, kind, holes=i == 0)

    def splash(self, x, y, r, colour):
        """Milk or juice that jumps."""
        c = rgb(colour)
        pts = []
        for i in range(40):
            a = i * 2 * math.pi / 40
            k = r * (1 + (.55 if i % 5 == 0 else 0) * rng.uniform(.5, 1) + .06 * math.sin(a * 3))
            pts.append((x + k * math.cos(a), y + k * .8 * math.sin(a)))
        self.layer(lambda d: d.polygon(pts, fill=(*mix(c, (0, 0, 0), .25), 255)), 5)
        self.layer(lambda d: d.polygon([(x + (p - x) * .92 - 4, y + (q - y) * .9 - 8) for p, q in pts], fill=(*c, 255)), 4)
        for _ in range(9):
            a, k, s = rng.uniform(0, 6.28), rng.uniform(1.3, 1.9) * r, rng.uniform(.05, .13) * r
            self.d.ellipse([x + k * math.cos(a) - s, y + k * .7 * math.sin(a) - s, x + k * math.cos(a) + s, y + k * .7 * math.sin(a) + s], fill=c)

    def ball(self, x, y, r, colour, squash=1.0, leaf=False):
        self.shadow((x - r, y - r * squash, x + r, y + r * squash), 12, 90)
        c = rgb(colour)
        for i in range(16):
            t = i / 15
            k = r * (1 - t * .85)
            self.d.ellipse([x - k - r * .3 * t, y - (k + r * .34 * t) * squash, x + k - r * .3 * t, y + (k - r * .34 * t) * squash], fill=mix(mix(c, (0, 0, 0), .32), mix(c, (255, 255, 255), .5), t ** 1.4))
        if leaf:
            self.d.polygon([(x, y - r * .9), (x + r * .5, y - r * 1.4), (x + r * .95, y - r * 1.15), (x + r * .4, y - r * .85)], fill=(58, 150, 52))

    def star(self, x, y, r, colour, points=5, inner=.45, turn=0.0):
        self.d.polygon([(x + (r if i % 2 == 0 else r * inner) * math.sin(turn + i * math.pi / points), y - (r if i % 2 == 0 else r * inner) * math.cos(turn + i * math.pi / points)) for i in range(points * 2)], fill=rgb(colour))

    def flower(self, x, y, r, petal, heart):
        for i in range(6):
            a = i * math.pi / 3
            px, py = x + r * .6 * math.cos(a), y + r * .6 * math.sin(a)
            self.d.ellipse([px - r * .42, py - r * .42, px + r * .42, py + r * .42], fill=rgb(petal), outline=mix(rgb(petal), (0, 0, 0), .15), width=3)
        self.d.ellipse([x - r * .3, y - r * .3, x + r * .3, y + r * .3], fill=rgb(heart))

    def label(self, x0, y0, x1, y1, colour, line="ffffff", r=60):
        """The place of the name: the game writes on it."""
        self.d.rounded_rectangle([x0, y0, x1, y1], r, fill=rgb(colour), outline=rgb(line), width=9)

    def done(self, foil=.10):
        """The light on the foil: long soft folds and the welded ends."""
        def folds(d):
            for _ in range(9):
                x, w = rng.uniform(0, W), rng.uniform(10, 46)
                d.polygon([(x, 0), (x + w, 0), (x + w + rng.uniform(-90, 90), H), (x + rng.uniform(-90, 90), H)], fill=(255, 255, 255, round(255 * foil)))
        self.layer(folds, 14)
        return self.im


def cells():
    c = Cell("7a3412", "3a1406"); c.rays(300, 260, "c8762c", 20, 70); c.biscuit(800, 250, 170, "c98a3c", "round", "8a4a14"); c.splash(560, 420, 70, "d98a2a"); yield c.done(.14)      # caramel
    c = Cell("dfe8f2", "9fb4cc", True); c.d.polygon([(0, 90), (330, 170), (330, 340), (0, 430)], fill=rgb("f05a1c")); c.d.polygon([(0, 160), (240, 210), (240, 300), (0, 360)], fill=rgb("ffd23c")); c.d.polygon([(330, 130), (820, 130), (1000, 256), (820, 382), (330, 382)], fill=rgb("1d56b8")); c.d.polygon([(820, 130), (1000, 256), (820, 382)], fill=rgb("f2b63a")); [c.star(rng.uniform(360, 1000), rng.choice([60, 90, 430, 460]), 26, "f05a1c") for _ in range(7)]; yield c.done(.2)      # comet
    c = Cell("4a2ab4", "2a1470"); [c.ball(rng.uniform(60, 980), rng.choice([60, 110, 420, 460]), 30, k) for k in ("f0443c", "46c85a", "ffd23c", "38a8f0", "f0443c", "ffd23c", "46c85a", "ff8ac0")]; c.biscuit(840, 256, 165, "dca050", "round", "4a2410", False); [c.ball(840 + s * 60, 215, 22, "ffffff") for s in (-1, 1)]; c.d.arc([760, 200, 920, 350], 20, 160, fill=rgb("ffffff"), width=18); yield c.done()      # laugh
    c = Cell("6b3a1c", "3c1c0c"); c.band(20, 90, "d8b060"); [c.flower(110 + i * 90, 420 - 30 * (i % 2), 52, "ffe56a", "e08a1c") for i in range(4)]; [c.sandwich(640 + i * 130, 210 + i * 30, 115, "e0b060", "f2dca8", "square") for i in range(3)]; yield c.done()      # jasmine
    c = Cell("ffd62e", "f5a50c"); c.band(420, 512, "7a3cb0"); c.biscuit(845, 165, 78, "e0b060", "long", turn=-.12); c.biscuit(835, 315, 78, "4a2010", "long", "2c1008", turn=.08); [c.star(80 + i * 120, 60, 24, "ffffff") for i in range(5)]; yield c.done()      # apache
    c = Cell("c01830", "6e0818"); c.band(48, 66, "f0c860"); c.band(446, 464, "f0c860"); [c.biscuit(690 + x, 250 + y, 120, "e9ae4c") for x, y in ((0, 60), (230, 70), (120, -50))]; yield c.done(.16)      # salty
    c = Cell("1c3ca8", "0c1a5c"); c.rays(800, 250, "4a78f0", 24, 80); c.star(800, 256, 235, "ffd23c"); c.sandwich(800, 240, 125, "c9873a", "3c1a0c"); [c.star(rng.uniform(40, 560), rng.choice([60, 450]), 22, "ffffff") for _ in range(6)]; yield c.done()      # star
    c = Cell("f58a1c", "c8500a"); [c.ball(x, y, r, "ff9a20", 1, True) for x, y, r in ((880, 170, 100), (740, 330, 120), (930, 370, 90))]; c.flower(600, 110, 48, "ffffff", "ffd23c"); yield c.done()      # orange
    c = Cell("8a3cb8", "4a1478"); c.swoosh("f6e2f8", 380); [c.sandwich(700 + i * 190, 220 + 30 * i, 135, "d8a050", "4a2010") for i in range(2)]; c.splash(560, 400, 50, "5a2814"); yield c.done()      # lavender
    c = Cell("5a2210", "2a0c04"); c.d.polygon([(0, 0), (420, 0), (300, 512), (0, 512)], fill=rgb("d01c1c")); [c.biscuit(780, 130 + i * 110, 78, "8a4a20", "long", "3a180a") for i in range(3)]; yield c.done(.14)      # wafer
    c = Cell("ffc21c", "ee8a08"); c.swoosh("7a2c10", 350, 60, 200); c.biscuit(760, 210, 92, "5a2a12", "long", "d98a2a", turn=-.25); c.star(90, 90, 40, "ffffff"); yield c.done()      # golden bar
    c = Cell("1a1a1e", "2c6a2c"); c.rays(760, 250, "ffd23c", 16, 90); [c.ball(rng.uniform(620, 960), rng.uniform(130, 390), rng.uniform(34, 52), "ffb01c", rng.uniform(.6, 1)) for _ in range(17)]; c.d.polygon([(560, 420), (700, 330), (740, 440)], fill=rgb("ffd84a")); yield c.done(.08)      # crisps
    for a, b, fruit in (("cfe89a", "5a9a2c", "avocado"), ("ff9ab0", "e0284e", "berry"), ("ffe07a", "f59a14", "mango"), ("ffc08a", "f07a28", "peach")):
        # u runs up the carton, so everything is drawn lying down.
        c = Cell("1a3c98", "0c2264"); c.d.polygon([(0, 60), (640, 20), (640, 492), (0, 452)], fill=rgb(b)); c.d.polygon([(40, 90), (600, 60), (600, 452), (40, 422)], fill=rgb(a)); c.splash(690, 256, 150, a)
        if fruit == "avocado":
            c.ball(800, 170, 110, "3c6a1e"); c.d.ellipse([715, 85, 885, 255], fill=rgb("dcea8c")); c.ball(800, 170, 46, "7a4a20"); [c.ball(x, y, 34, "c8863c", .6) for x, y in ((760, 370), (860, 340), (900, 400))]
        elif fruit == "berry":
            for x, y in ((790, 160), (860, 340), (700, 370)):
                c.ball(x, y, 88, "e01c30"); [c.d.ellipse([x + 60 * math.cos(k) * (k % 1.3) - 4, y + 60 * math.sin(k) * (k % 1.3) - 6, x + 60 * math.cos(k) * (k % 1.3) + 4, y + 60 * math.sin(k) * (k % 1.3) + 6], fill=rgb("ffd880")) for k in range(1, 12)]; c.star(x + 80, y, 44, "3c9a34", 6)
        elif fruit == "mango":
            c.ball(810, 160, 105, "ffa81c", .85, True); c.ball(860, 350, 90, "ff7a2c"); [c.d.rectangle([690 + i * 44, 330, 726 + i * 44, 400], fill=rgb("ffd23c")) for i in range(2)]
        else:
            c.ball(800, 165, 108, "ff8a4a", 1, True); c.ball(860, 360, 92, "ffa050"); c.d.ellipse([720, 330, 790, 400], fill=rgb("8a3a1c"))
        yield c.done(.05)
    c = Cell("1c8ed0", "5cc4ee"); c.band(330, 512, "f4fafd", 20); c.splash(800, 330, 60, "ffffff"); c.splash(230, 340, 50, "ffffff"); yield c.done(.04)      # yoghurt
    c = Cell("ff6ab0", "d81c6c"); c.rays(512, 256, "ffffff", 12, 110); [c.ball(rng.uniform(60, 960), rng.uniform(60, 450), 28, k) for k in ("ffd23c", "46c8f0", "ffffff", "8a3cb8") * 2]; yield c.done()      # lollipop
    c = Cell("e6f06a", "9ac81c"); c.band(150, 370, "1c7a34"); c.ball(820, 256, 120, "f0e01c", .85, True); c.d.ellipse([560, 190, 690, 320], fill=rgb("fff6a0"), outline=rgb("d8c81c"), width=14); yield c.done(.05)      # lemonade
    c = Cell("c8141c", "7a0810"); c.band(40, 64, "ffd23c"); c.band(448, 472, "ffd23c"); c.shadow((640, 120, 960, 420))      # rialto
    c.d.polygon([(800, 80), (985, 415), (615, 415)], fill=rgb("5a2a12")); c.d.polygon([(800, 128), (945, 395), (655, 395)], fill=rgb("7a3e1c"))
    [c.d.line([(690 + i * 45, 390), (740 + i * 26, 250 - 20 * (i % 2))], fill=rgb("f6e6c8"), width=9) for i in range(5)]; yield c.done()
    c = Cell("0c6a3c", "04381c"); c.band(40, 70, "e8c050"); c.band(442, 472, "e8c050"); c.ball(800, 270, 110, "d8dce4", .8); c.d.polygon([(890, 230), (985, 180), (960, 290), (890, 300)], fill=rgb("c8ccd6")); [c.d.polygon([(560 + i * 50, 380), (610 + i * 50, 310), (625 + i * 50, 390)], fill=rgb("5ac04a")) for i in range(3)]; yield c.done(.06)      # tea
    c = Cell("2a5cc0", "173c90"); [c.star(100 + i * 160, 256 + 90 * (-1) ** i, 34, "ffffff", 8, .5) for i in range(6)]; yield c.done(.05)      # sugar loaf
    c = Cell("e0a858", "b87a30"); [c.d.ellipse([x, y, x + 6, y + 5], fill=rgb("f6dca8")) for x, y in ((rng.uniform(0, W), rng.uniform(0, H)) for _ in range(900))]; [c.d.arc([100 + i * 200, 60, 420 + i * 200, 450], 300, 60, fill=rgb("8a5420"), width=8) for i in range(4)]; yield c.done(0)      # bread
    c = Cell("ffcf24", "f09a08"); c.rays(300, 256, "ffffff", 14, 60); c.band(430, 512, "c8141c"); [c.biscuit(800 + x, 230 + y, 105, "d99a48", "square") for x, y in ((-60, 40), (50, -20))]; yield c.done()      # ok
    # Boxes that fill the shelves.
    for a, b, k in (("8a5418", "5c340c", "e8c050"), ("c81c5a", "86103c", "ffd6e6"), ("1c7ab0", "0c4a74", "ffffff"), ("e8c21c", "c08a08", "a01c1c"), ("e8e8e4", "c4c4bc", "2a8a5a"), ("b01c1c", "6e0c0c", "ffd23c"), ("2a7a4a", "124a2a", "f6e8b0"), ("f0f4f8", "b8d0e8", "2a6ac0")):
        c = Cell(a, b); c.band(60, 84, k); c.band(428, 452, k); c.star(512, 256, 120, k, rng.choice([5, 8, 12]), .6); c.label(180, 190, 400, 320, a, k, 40); yield c.done(.05)


# "3assiri" in Arabic. Pillow does not join the letters, so they are given joined, the last one first.
ASSIRI = "\u064a\ufeae\ufef4\ufebc\ufecb"
# cell: name, middle, size, colour, edge, slope in degrees, font. The juices are written up the carton.
NAMES = {
    0: ("Caramel", (300, 270), 170, "f2dca0", "3a1606", 6, "Lalezar-Regular"), 1: ("Fusée", (560, 256), 190, "ffffff", "0c2264", 0, "Lalezar-Regular"),
    2: ("LOCO", (300, 250), 215, "ffe23c", "1c0a50", 7, "Lalezar-Regular"), 3: ("6 Sandwiches", (292, 165), 94, "ffffff", "2a1006", 0, "Lalezar-Regular"),
    4: ("APACHE", (330, 260), 190, "d81c1c", "ffffff", 4, "Lalezar-Regular"), 5: ("Solty", (280, 256), 210, "ffffff", "5a0410", 5, "Rakkas-Regular"),
    6: ("PRINCE", (330, 240), 190, "ffffff", "0a1450", 4, "Lalezar-Regular"), 7: ("ORANJIS", (310, 280), 165, "ffffff", "8a3204", 0, "Lalezar-Regular"),
    8: ("Diafy", (280, 190), 215, "ffffff", "4a1478", 6, "Rakkas-Regular"), 9: ("TANGO", (330, 256), 200, "ffffff", "a00c10", 8, "Lalezar-Regular"),
    10: ("tagger", (320, 210), 215, "1c50b8", "ffffff", 0, "Lalezar-Regular"), 11: ("FAKIAT", (755, 92), 150, "ffc21c", "101010", 4, "Lalezar-Regular"),
    12: ("Assiri", (345, 256), 235, "143a9c", "ffffff", 0, "Lalezar-Regular"), 13: (ASSIRI, (345, 240), 250, "143a9c", "ffffff", 0, "Lalezar-Regular"),
    14: ("Assiri", (345, 256), 235, "143a9c", "ffffff", 0, "Lalezar-Regular"), 15: (ASSIRI, (345, 240), 250, "143a9c", "ffffff", 0, "Lalezar-Regular"),
    16: ("Perly", (512, 200), 260, "ffffff", "0c4a88", 5, "Rakkas-Regular"), 18: ("7up", (330, 256), 250, "ffffff", "0c5a24", 6, "Lalezar-Regular"),
    19: ("Rialto", (310, 256), 210, "ffffff", "4a0408", 5, "Rakkas-Regular"), 23: ("OK", (300, 235), 320, "c8141c", "ffffff", 6, "Lalezar-Regular"),
}


def write_name(im, text, middle, size, colour, edge, slope, font):
    """Thick lettering with an edge and a soft shadow, on the finished wrapper."""
    letters = ImageFont.truetype(str(ROOT / f"ui/fonts/{font}.ttf"), size)
    top = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(top).text(middle, text, font=letters, anchor="mm", fill=(*rgb(colour), 255), stroke_width=max(8, size // 14), stroke_fill=(*rgb(edge), 255))
    top = top.rotate(slope, Image.BICUBIC, center=middle)
    dark = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dark.putalpha(top.getchannel("A").point(lambda v: v * 0.55).filter(ImageFilter.GaussianBlur(9)))
    im = im.convert("RGBA")
    im.alpha_composite(ImageChops.offset(dark, 8, 12))
    im.alpha_composite(top)
    return im.convert("RGB")


sheet = Image.new("RGB", (2048, 2048), (255, 255, 255))
for i, im in enumerate(cells()):
    if i in NAMES:
        im = write_name(im, *NAMES[i])
    sheet.paste(ImageEnhance.Color(im).enhance(1.05).resize((W // K, H // K), Image.LANCZOS), (i % 4 * 512, i // 4 * 256))
sheet.save(OUT / "packs.png")
print("cells", i + 1)
