"""Builds the roof of the second round and the view of Fes around it.

blender -b --factory-startup -P build_rooftop.py -- <project folder> [terrace panorama]

Uses the kit of build_medina.py. The players look towards +y (-z in Godot): green tiled roofs just
below, the minaret on the left (far away, only seen), then the medina climbing to dry hills.
"""
import math
import pathlib
import random
import sys

from mathutils import Vector
from mathutils.noise import noise

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_medina as kit
from build_medina import BRASS, CREAM, DARK, GREEN, IRON, OCHRE, SAND, TEAL, WALNUT, WHITE, Chunk, Frame, X, Y, Z, cable, cylinder, plant

OUT = kit.ROOT / "maps/rooftop/models"
HALF, FRONT, BACK = 4.6, 4.2, -5.6        # the terrace, around the circle
CIRCLE = 1.45                              # the same as circle_radius in top_config.tres
TILES = ("5fae86", "57a67e", "68b58c", "4f9a74", "74b893")
LIME = ["efe4cb", "e9dab8", "e4cfa6", "f0e8d6", "dcc49a", "e6d3b3", "d9b893", "f3ecdd", "cfae83", "e2c7a4"]


def dish(c, at, turn, r=0.42, tint="e9e6df"):
    """A satellite dish without any brand."""
    n, face = 14, Vector((math.sin(turn), -math.cos(turn), 0.55)).normalized()
    side = face.cross(Z).normalized()
    up = side.cross(face)
    centre = at + Z * 0.75
    ring = lambda q, back: [centre + (side * math.cos(2 * math.pi * i / n) + up * math.sin(2 * math.pi * i / n)) * r * q + face * back for i in range(n)]
    a, b, m = ring(1.0, 0.0), ring(0.55, -0.09), centre - face * 0.12
    for i in range(n):
        j = (i + 1) % n
        for pts in ([a[i], a[j], b[j], b[i]], [b[i], b[j], m]):
            c.poly("paint", pts, [(0, 0)] * len(pts), tint)
            c.poly("paint", pts[::-1], [(0, 0)] * len(pts), "8f8c86")
    cable(c, centre - up * r * 0.9, centre + face * r * 0.95, 0.0, IRON, 0.012, 1)
    cylinder(c, at, 0.022, 0.022, 0.75, IRON, 6)


def rail(c, a, b, height=1.05, bars=3, low=0.42):
    """The painted iron handrail of the picture."""
    along = b - a
    posts = max(1, round(along.length / 1.9))
    tint = "3f6f58"
    for i in range(posts + 1):
        cylinder(c, a + along * i / posts + Z * low, 0.024, 0.024, height - low, tint, 6)
    for k in range(bars):
        z = low + (height - low) * (k + 1) / bars
        cable(c, a + Z * z, b + Z * z, 0.0, tint, 0.026 if k == bars - 1 else 0.017, 1)


def tiled_roof(c, x0, x1, y0, y1, base, rise, along_x=True, tint=TILES[0], wall=CREAM, hip=0.0):
    """A long roof of green glazed tiles with its white ridge, on a lime washed wall."""
    if along_x:
        w, d = x1 - x0, y1 - y0
        sides = ((Vector((x0, y0, 0)), X, w, d), (Vector((x1, y1, 0)), -X, w, d))
        ends = ((Vector((x0, y1, 0)), -Y), (Vector((x1, y0, 0)), Y))
    else:
        w, d = y1 - y0, x1 - x0
        sides = ((Vector((x1, y0, 0)), Y, w, d), (Vector((x0, y1, 0)), -Y, w, d))
        ends = ((Vector((x0, y0, 0)), X), (Vector((x1, y1, 0)), -X))
    for o, u, length, depth in sides:
        f = Frame(c, o, u)
        f.rect("plaster", 0, length, base - 5.0, base, wall, 0, 4)
        f.strip("corbel", 0, length, base - 0.42, base, 0.04)
        n = max(3, round(depth / 2 / 0.30))
        for i in range(n):
            low, high = base + rise * i / n, base + rise * (i + 1) / n
            back = depth / 2 / n
            cut0, cut1 = hip * i / n, hip * (i + 1) / n
            y, h, metres = kit.TRIM["eave"]
            v = lambda t: 1 - (y + 2 + (h - 4) * (1 - t)) / 1024
            out = 0.22 - back * i
            pts = [f.at(cut0 - 0.15, low, out), f.at(length - cut0 + 0.15, low, out), f.at(length - cut1 + 0.15, high, out - back), f.at(cut1 - 0.15, high, out - back)]
            c.poly("trim", pts, [((p.dot(u)) / metres, v(t)) for p, t in zip(pts, (0, 0, 1, 1))], tint)
    for o, u in ends:
        f = Frame(c, o, u)
        f.rect("plaster", 0, d, base - 5.0, base, wall, 0, 4)
        if hip:
            n = max(3, round(hip / 0.30))
            for i in range(n):
                y, h, metres = kit.TRIM["eave"]
                v = lambda t: 1 - (y + 2 + (h - 4) * (1 - t)) / 1024
                a0, a1 = d / 2 * i / n, d / 2 * (i + 1) / n
                pts = [f.at(a0 - 0.1, base + rise * i / n, 0.15 - hip * i / n), f.at(d - a0 + 0.1, base + rise * i / n, 0.15 - hip * i / n),
                       f.at(d - a1 + 0.1, base + rise * (i + 1) / n, 0.15 - hip * (i + 1) / n), f.at(a1 - 0.1, base + rise * (i + 1) / n, 0.15 - hip * (i + 1) / n)]
                c.poly("trim", pts, [((p.dot(u)) / metres, v(t)) for p, t in zip(pts, (0, 0, 1, 1))], tint)
        else:
            pts = [f.at(0, base, 0), f.at(d, base, 0), f.at(d / 2, base + rise, 0)]
            c.poly("plaster", pts, [(p.dot(u) / 3.5, p.z / 3.5) for p in pts], wall)
    a, b = (Vector((x0 + hip, (y0 + y1) / 2, base + rise + 0.03)), Vector((x1 - hip, (y0 + y1) / 2, base + rise + 0.03))) if along_x else (Vector(((x0 + x1) / 2, y0 + hip, base + rise + 0.03)), Vector(((x0 + x1) / 2, y1 - hip, base + rise + 0.03)))
    cable(c, a, b, 0.0, "2f7a57", 0.10, 1)


def tower(c, base, w, h):
    """The square minaret of the picture: cream stone, green tile work, a small lantern on top."""
    for o, u in ((base + Vector((-w / 2, -w / 2, 0)), X), (base + Vector((w / 2, -w / 2, 0)), Y), (base + Vector((-w / 2, w / 2, 0)), -Y)):
        f = Frame(c, o, u)
        f.rect("plaster", 0, w, 0, h, "ead9b6", 0, 4)
        for i in range(4):
            top = h - 2.4 - i * (w - 1.0)
            f.cell("green_star", 0.5, w - 0.5, top - (w - 1.0), top, 0.05, "cfe0c4")
        f.box("plaster", 0.18, 0.5, h - 2.4 - 4 * (w - 1.0), h - 2.4, 0, 0.12, "f1e4c6")
        f.box("plaster", w - 0.5, w - 0.18, h - 2.4 - 4 * (w - 1.0), h - 2.4, 0, 0.12, "f1e4c6")
        f.strip("lattice_h", 0, w, h - 2.0, h - 0.2, 0.08, "7fc6a0")
        f.box("plaster", -0.1, w + 0.1, h - 0.2, h, 0, 0.2, CREAM)
        f.rect("paint", w / 2 - 0.3, w / 2 + 0.3, h - 6.4, h - 5.0, DARK, 0.09, 9)
        for i in range(6):
            f.box("plaster", w * (i + 0.2) / 6, w * (i + 0.8) / 6, h, h + 0.7, -0.4, 0.0, CREAM)
    s, k = w * 0.5, h * 0.17
    for o, u in ((base + Vector((-s / 2, -s / 2, h)), X), (base + Vector((s / 2, -s / 2, h)), Y), (base + Vector((-s / 2, s / 2, h)), -Y)):
        f = Frame(c, o, u)
        f.rect("plaster", 0, s, 0, k, "ead9b6", 0, 4)
        f.cell("green_star", 0.25, s - 0.25, k * 0.25, k * 0.25 + s - 0.5, 0.04, "cfe0c4")
        f.strip("lattice_h", 0, s, k - 0.9, k, 0.05, "7fc6a0")
    top = base + Z * (h + k)
    cylinder(c, top, s * 0.46, 0.0, s * 0.55, GREEN, 10)
    for z, r in ((0.55, 0.26), (1.05, 0.19), (1.45, 0.12)):
        cylinder(c, top + Z * z * s * 0.6, r, r * 0.4, r * 1.7, BRASS, 8)


# --- The terrace ----------------------------------------------------------------------------------

def terrace():
    c, rng = Chunk(), random.Random(12)
    # Small terracotta tiles (bejmat), worn pale where people walk.
    n = 0.85
    x = -HALF
    while x < HALF - 0.01:
        y = BACK
        while y < FRONT - 0.01:
            far = math.hypot(x + n / 2, y + n / 2)
            tint = ("e7c3a4", "dfb696", "ebcbae", "e2bd9d")[rng.randrange(4)] if far < 2.6 else ("cf9d7e", "c9957a", "d6a688", "c58e72")[rng.randrange(4)]
            w, d = min(n, HALF - x), min(n, FRONT - y)
            c.patch("brick", Vector((x, y, 0)), X * w, Y * d, tint, 1.0, lambda s, t, x=x, y=y, w=w, d=d: ((x + s * w) / 1.25, (y + t * d) / 1.25))
            y += n
        x += n
    # The chalk circle, drawn by hand, and a star of zellige in its middle.
    steps = 120
    for lap in range(2):
        for i in range(steps):
            a0, a1 = 2 * math.pi * i / steps, 2 * math.pi * (i + 1) / steps
            if noise(Vector((math.cos(a0) * 3, math.sin(a0) * 3, lap * 5.0))) < -0.42:
                continue
            wide = lambda a: 0.020 + 0.010 * noise(Vector((math.cos(a) * 6, math.sin(a) * 6, 3.0 + lap)))
            r = lambda a: CIRCLE + 0.012 * noise(Vector((math.cos(a) * 2, math.sin(a) * 2, 9.0 + lap))) + lap * 0.018
            p = [Vector((math.cos(a) * (r(a) + k * wide(a)), math.sin(a) * (r(a) + k * wide(a)), 0.004 + lap * 0.001)) for a, k in ((a0, -1), (a0, 1), (a1, 1), (a1, -1))]
            c.poly("paint", p, [(0, 0)] * 4, "f4f0e6")
    x0, y0, w, h = kit.CELL["blue_star"]
    c.patch("trim", Vector((-0.40, -0.40, 0.003)), X * 0.80, Y * 0.80, "f2ead8", 9, lambda s, t: ((x0 + w * s) / 1024, 1 - (y0 + h * (1 - t)) / 1024))

    # Low red painted wall and green handrail in front, as in the picture.
    f = Frame(c, (-HALF, FRONT, 0), X)
    f.box("plaster", 0, 2 * HALF, 0, 0.42, -0.30, 0.0, "a8483a", 1.2)
    f.box("plaster", -0.05, 2 * HALF + 0.05, 0.42, 0.48, -0.34, 0.05, "b9584a", 1.2)
    rail(c, Vector((-HALF, FRONT + 0.14, 0)), Vector((HALF, FRONT + 0.14, 0)), 1.12, 3, 0.48)
    # Side walls: lime, a band of zellige, a stepped top.
    for side in (-1, 1):
        f = Frame(c, (side * HALF, FRONT if side > 0 else BACK, 0), -Y if side > 0 else Y)
        length = FRONT - BACK
        cuts = [0.0, 2.6, 5.2, length]
        heights = [0.95, 1.35, 2.3] if side > 0 else [2.3, 1.35, 0.95]
        for a, b, high in zip(cuts, cuts[1:], heights):
            f.rect("plaster", a, b, 0, high, "f3e9d4", 0, 1.0)
            f.box("plaster", a - 0.02, b + 0.02, high, high + 0.08, -0.26, 0.05, "f6efdf", 1.2)
            f.rect("plaster", a, b, -0.02, 0.02, "f3e9d4", -0.24, 3)
        f.strip("lattice_h", 0, length, 0.10, 0.52, 0.015, "ffffff")
        f.box("plaster", 0, length, 0.52, 0.56, 0, 0.03, TEAL, 2)
    # The little house of the stairs, behind on the left, with its door ajar.
    f = Frame(c, (-HALF, BACK + 0.9, 0), X)
    f.rect("plaster", 0, 2 * HALF, 0, 2.9, "efe2c6", 0, 1.0)
    f.box("plaster", 0, 2 * HALF, 2.9, 3.0, -0.2, 0.1, WHITE, 2)
    kit.studded_door(f, 1.6, 0.95, 2.05, "3b6f8a", CREAM)
    kit.window(f, 4.6, 1.1, 0.8, 0.95)

    # Washing on the line, a rug airing on the wall.
    a, b = Vector((HALF - 0.2, BACK + 1.3, 2.25)), Vector((HALF - 0.2, 0.7, 2.05))
    for p in (a, b):
        cylinder(c, Vector((p.x, p.y, 0)), 0.03, 0.03, p.z + 0.05, WALNUT, 6)
    cable(c, a, b, 0.10, "d8d2c4", 0.007)
    at = 0.12
    for index, (wide, drop) in enumerate(((0.75, 1.05), (0.60, 0.80), (0.85, 1.15), (0.55, 0.75))):
        rows = []
        for t in range(6):
            row = []
            for i in range(9):
                s = at + (i / 8) * wide / (b - a).length
                top = a.lerp(b, s) - Z * 0.10 * 4 * s * (1 - s)
                fold = 0.05 * math.sin(i * 1.7 + index) * t / 5
                row.append(top - Z * drop * (1 - 0.03 * math.sin(i * 2.0)) * t / 5 + X * (fold - 0.07 * (t / 5) ** 2))
            rows.append(row)
        tint = ("f4f1ea", "d95f43", "f2e6c4", "4f86a8")[index]
        c.cloth(index % 4, rows, tint, rug=False)
        c.cloth(index % 4, [r[::-1] for r in rows], tint, rug=False)
        at += (wide + 0.10) / (b - a).length
    rug = lambda x, k: [[Vector((x + (i / 6 - 0.5) * 1.15, FRONT + 0.30 * (t / 2 - 0.5) + 0.14 if t <= 2 else FRONT - 0.03 - 0.01 * math.sin(i * 1.3), 0.50 if t <= 2 else 0.50 - (t - 2) * 0.10)) for i in range(7)] for t in range(6)]
    c.cloth(1, [r[::-1] for r in rug(-2.9, 0)][::-1], rug=True)

    # Tea in the corner, pots of mint and geranium, a dish.
    c.thing("small_wooden_table_01", Vector((-3.35, 1.15, 0)), 8, (0.9, 1.0, 0.95), True)
    for k, a in enumerate((70, 200, 320)):
        r = math.radians(a)
        c.thing("wooden_stool_02", Vector((-3.35 + math.cos(r) * 0.80, 1.15 + math.sin(r) * 0.80, 0)), a, 1.0, True)
    c.thing("brass_pot_01", Vector((-3.35, 1.15, 0.50)), 40, 0.75, True)
    for i, (x, y, s) in enumerate(((-4.2, 3.7, 0.85), (-3.55, 3.85, 0.62), (4.15, 3.75, 0.95), (3.5, 3.9, 0.6), (4.2, 2.9, 0.7), (-4.25, -4.2, 0.9))):
        plant(c, Vector((x, y, 0)), s)
    for i in range(26):
        k = i % 3
        x, y, s = ((-3.55, 3.85, 0.62), (3.5, 3.9, 0.6), (4.2, 2.9, 0.7))[k]
        r = i * 2.4
        cylinder(c, Vector((x + math.cos(r) * 0.17 * s, y + math.sin(r) * 0.17 * s, (0.80 + 0.22 * ((i * 5) % 7) / 7) * s)), 0.03, 0.012, 0.03, ("d2302f", "e0567a")[k % 2], 5)
    dish(c, Vector((3.4, BACK + 1.35, 0)), math.radians(155), 0.45)
    c.thing("plastic_crate_01", Vector((3.9, -3.4, 0)), 12, 1.0)
    c.thing("wooden_crate_02", Vector((-4.1, -2.9, 0)), 80, 1.0)
    c.thing("wicker_basket_02", Vector((-4.05, -2.2, 0)), 30, 1.1)
    # The outside of our own house, seen over the wall.
    f = Frame(c, (-HALF - 0.3, FRONT + 0.32, 0), X)
    return c


# --- The view -------------------------------------------------------------------------------------

def land(x, y):
    """Height of the ground: a hollow where the river runs, then the hills in the north."""
    far = math.hypot(x, y)
    hills = max(0.0, (far - 170) / 230)
    ridge = 30 + 15 * noise(Vector((x / 170, 1.3, 0.0))) + 9 * noise(Vector((x / 60, 4.0, 0.0)))
    return -9.5 - 5.0 * math.sin(min(1.0, far / 160) * math.pi) + ridge * hills ** 1.15 * 1.35 + 2.0 * noise(Vector((x / 45, y / 45, 2.0)))


def house(c, rng, x, y, w, d, base, h, tint, near):
    """One white house of the medina: the walls we can see, its terrace, a few windows."""
    top = base + h
    f = Frame(c, (x - w / 2, y - d / 2, 0), X)
    f.rect("plaster", 0, w, base, top, tint, 0, 6)
    side = Frame(c, (x - w / 2, y + d / 2, 0), -Y) if x > 0 else Frame(c, (x + w / 2, y - d / 2, 0), Y)
    side.rect("plaster", 0, d, base, top, tint, 0, 6)
    c.patch("plaster", Vector((x - w / 2, y - d / 2, top - 0.45)), X * w, Y * d, rng.choice(("d8c4a2", "c9ad8a", "b98d72", "dccdb2")), 9)
    # The low wall around the terrace shows its inner face at the back.
    back = Frame(c, (x - w / 2, y + d / 2 - 0.2, 0), X)
    back.rect("plaster", 0, w, top - 0.45, top + 0.25, tint, 0, 9)
    for _ in range(rng.randrange(1, 4) + (2 if near else 0)):
        u, z, s = rng.uniform(0.7, max(0.8, w - 0.7)), base + h * rng.uniform(0.45, 0.88), rng.uniform(0.32, 0.55)
        f.rect("paint", u - s / 2, u + s / 2, z - s * 0.75, z + s * 0.75, rng.choice(("3a2f28", "2d2a2b", "4a3a2e", "35505a")), 0.03, 9)
    if rng.random() < 0.40:
        s = min(w, d) * rng.uniform(0.35, 0.5)
        g = Frame(c, (x - s / 2 + rng.uniform(-0.2, 0.2) * w, y - s / 2, 0), X)
        k = rng.uniform(1.8, 2.8)
        g.box("plaster", 0, s, top - 0.45, top + k, -s, 0, rng.choice(LIME), 9)
    if near and rng.random() < 0.55:
        dish(c, Vector((x + rng.uniform(-0.3, 0.3) * w, y, top - 0.45)), math.radians(rng.uniform(140, 200)), rng.uniform(0.40, 0.55), rng.choice(("e9e6df", "d9d4c8", "e0b63c")))
    if rng.random() < 0.18:
        cable(c, Vector((x, y, top)), Vector((x, y, top + 2.0)), 0.0, "55524e", 0.03, 1)


def panorama():
    c, rng = Chunk(), random.Random(5)
    # Roofs of green tiles just below the terrace.
    base = -2.3
    tiled_roof(c, -26, -7.0, 9.0, 16.0, base + 1.2, 2.2, True, TILES[0], hip=2.6)
    tiled_roof(c, -5.6, 1.4, 8.2, 12.6, base, 1.5, True, TILES[1])
    tiled_roof(c, 2.6, 7.6, 8.0, 22.0, base + 0.3, 1.8, False, TILES[2], hip=1.6)
    tiled_roof(c, 9.0, 24.0, 9.5, 14.0, base - 0.4, 1.6, True, TILES[3])
    tiled_roof(c, -5.0, 1.0, 14.2, 19.6, base + 0.4, 1.9, True, TILES[4], hip=1.6)
    tiled_roof(c, 9.4, 26.0, 16.2, 21.4, base + 0.1, 1.8, True, TILES[1])
    tiled_roof(c, -25.0, -7.5, 18.0, 25.5, base + 2.0, 3.0, True, TILES[2], hip=3.0)
    tiled_roof(c, -5.5, 6.0, 24.0, 29.5, base + 0.4, 1.8, True, TILES[0])
    tiled_roof(c, 8.5, 21.0, 24.0, 29.0, base, 1.7, True, TILES[4], hip=1.5)
    f = Frame(c, (-27, 8.2, 0), X)
    f.rect("plaster", 0, 54, -10, base - 0.4, "e8d6b2", 0, 6)
    c.patch("plaster", Vector((-40, 4.7, base - 0.7)), X * 80, Y * 28, "cdb48f", 3)
    for x, y in ((-3.0, 13.4), (8.3, 15.0), (1.9, 20.8), (-6.4, 17.0), (7.9, 23.2), (12.0, 15.1)):
        dish(c, Vector((x, y, base - 0.7)), math.radians(rng.uniform(150, 200)), 0.5, rng.choice(("e0b63c", "e9e6df", "d9d4c8")))
    tower(c, Vector((-17.0, 52.0, -9.0)), 5.0, 26.5)

    # The medina: houses against houses, smaller and simpler with the distance.
    placed = 0
    y = 33.0
    while y < 250:
        depth = 6.0 + y * 0.028
        half = 30 + y * 1.05
        x = -half + rng.uniform(0, 4)
        while x < half:
            w = rng.uniform(4.5, 8.5) * (1 + y / 330)
            if not (y < 60 and -25 < x + w / 2 < -9):
                at = Vector((x + w / 2, y + rng.uniform(-1.5, 1.5)))
                ground = land(at.x, at.y)
                # The town thins out on the slopes.
                if y < 165 or noise(Vector((at.x / 40, at.y / 40, 7.0))) > (y - 165) / 130 - 0.35:
                    house(c, rng, at.x, at.y, w * 1.02, depth * 1.05, ground - 3, 3 + rng.uniform(4.6, 9.0) + (3.5 if rng.random() < 0.07 else 0), rng.choice(LIME), y < 75)
                    placed += 1
            x += w
        y += depth
    # A second, thinner tower far away, and two green roofs among the houses.
    tower(c, Vector((46.0, 128.0, land(46, 128))), 3.6, 19.0)
    tiled_roof(c, 26, 40, 78, 88, land(33, 83) + 7.5, 3.2, True, TILES[1], hip=3.0)
    tiled_roof(c, -62, -46, 96, 108, land(-54, 102) + 8.0, 3.6, True, TILES[0], hip=3.4)

    # Ground and hills.
    cols, rows = 90, 44
    grid = []
    for j in range(rows + 1):
        far = 30 + (560 - 30) * (j / rows) ** 1.35
        grid.append([Vector((math.sin(a) * far, math.cos(a) * far, 0)) for a in (math.radians(-78 + 156 * i / cols) for i in range(cols + 1))])
    for row in grid:
        for p in row:
            p.z = land(p.x, p.y)
    for j in range(rows):
        for i in range(cols):
            pts = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
            m = (pts[0] + pts[2]) / 2
            k = noise(Vector((m.x / 26, m.y / 26, 1.0))) + 0.5 * noise(Vector((m.x / 9, m.y / 9, 4.0)))
            tint = "b89a68" if k > 0.25 else "c9ac7a" if k > -0.1 else "a98d5c" if k > -0.4 else "8f8a58"
            c.normals[len(c.faces)] = [Vector((-(land(p.x + 3, p.y) - land(p.x - 3, p.y)) / 6, -(land(p.x, p.y + 3) - land(p.x, p.y - 3)) / 6, 1)).normalized() for p in pts]
            c.poly("paint", pts, [(0, 0)] * 4, tint)
    # Olive trees on the slopes, cypresses between the houses.
    for _ in range(620):
        a, far = math.radians(rng.uniform(-70, 70)), rng.uniform(150, 420)
        x, y = math.sin(a) * far, math.cos(a) * far
        if noise(Vector((x / 35, y / 35, 12.0))) < 0.02:
            continue
        r = rng.uniform(1.4, 2.8)
        cylinder(c, Vector((x, y, land(x, y) - 0.4)), r * 0.7, r, r * 0.8, rng.choice(("5d6a3f", "6a7547", "4f5d38")), 6, cap=False)
        cylinder(c, Vector((x, y, land(x, y) - 0.4 + r * 0.8)), r, r * 0.15, r * 0.9, rng.choice(("66744a", "728050", "58663f")), 6)
    for _ in range(26):
        x, y = rng.uniform(-90, 90), rng.uniform(55, 170)
        cylinder(c, Vector((x, y, land(x, y))), 1.0, 0.08, rng.uniform(11, 15), "34492f", 7)
    # On the ridge: the old fort, and the broken arches of the tombs.
    x, y = -120.0, 385.0
    f = Frame(c, (x, y, land(x + 20, y) - 6), X)
    f.box("plaster", 0, 52, 0, 15, -16, 0, "c79f6c", 9)
    for i in range(3):
        f.box("plaster", i * 21, i * 21 + 10, 0, 21, -9, 5, "bd9562", 9)
    x, y = 62.0, 380.0
    g = Frame(c, (x, y, land(x + 8, y) - 4), X)
    for i in range(3):
        g.wall("plaster", i * 9, i * 9 + 8, 0, 17 - 3 * i, "c9a270", [kit.Arch(i * 9 + 4, 1.7, 7.5 - i, 2.0)], 0, 9)
        g.box("plaster", i * 9, i * 9 + 0.4, 0, 17 - 3 * i, -7, 0, "b58d5c", 9)
    print(placed, "houses")
    return c


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = sys.argv[sys.argv.index("--") + 2:] or ["terrace", "panorama"]
    for name in wanted:
        kit.export(name, {"terrace": terrace, "panorama": panorama}[name](), OUT)
