"""Builds the Casablanca boulevard: 60 m chunks with four lanes, white Art Deco
buildings, shops, balconies, a tram crossing and street furniture.

blender -b --factory-startup -P build_casablanca.py -- <project folder> [chunk names]

Same units and tools as build_medina.py: x across, y forwards, z up, one mesh per chunk.
"""
import math
import pathlib
import random
import sys

from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_medina as kit
from build_medina import Chunk, Frame, Rect, ROOT, X, Y, Z, IRON, cable, cylinder, export, umbrella

OUT = ROOT / "maps/casablanca/models"
OUT.mkdir(parents=True, exist_ok=True)
NAMES = [a for a in sys.argv[sys.argv.index("--") + 2:]]

LENGTH, LANE = 60.0, 3.5
ROAD = 2 * LANE             # kerb line
FACE = 11.6                 # front of the buildings
KERB = 0.16
kit.TILE.update({"asphalt": 6.0, "sidewalk": 2.6, "shutter": 2.4, "window": 1.0, "metal": 1.0, "signs": 1.0, "perforated": 7.0, "office": 12.8, "billboards": 1.0, "leaves": 1.0})

WHITES = ["f6f2e8", "efe9db", "f4eee2", "e9e3d6", "f1e6d2", "e6e4df"]
LINE, RED, KERB_WHITE = "e4e1d8", "a8261f", "d9d5ca"
STEEL = "c9ced2"
BLUE, GREEN, BROWN = "2f5d80", "3c6650", "6d4a33"
GLASS, FRAME = "ffffff", "e8e4d8"


def sign(f, index, u0, u1, z0, z1, out):
    """One of the 16 invented shop signs of signs.png."""
    col, row = index % 2, index // 2
    f.box("metal", u0, u1, z0, z1, 0.0, out, "4a4a48")
    f.rect("signs", u0, u1, z0, z1, "ffffff", out + 0.006, 9,
           lambda s, t: ((col + 0.004 + 0.992 * s) / 2, 1 - (row + 0.99 - 0.98 * t) / 8))


def shop_glass(f, u0, u1, z0, z1, index, out):
    """The shop behind the glass: one of the 8 interiors at the top of window.png."""
    col, row = index % 4, index // 4
    # Wide shops show their interior twice, so nothing is stretched.
    n = max(1, round((u1 - u0) / (z1 - z0) / 1.15))
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        f.rect("window", a, b, z0, z1, GLASS, out, 9,
               lambda s, t: ((col + 0.02 + 0.96 * s) / 4, 1 - (row + 0.98 - 0.96 * t) / 4))


def flat_glass(f, u0, u1, z0, z1, out):
    """One of the 32 flats: curtains, blinds, a lamp. Chosen from its place, so it is always the same."""
    k = int(abs(math.sin(f.at(u0, z0).x * 12.9 + f.at(u0, z0).y * 78.2 + z0 * 37.7)) * 9973) % 32
    col, row = k % 8, k // 8
    f.rect("window", u0, u1, z0, z1, GLASS, out, 9,
           lambda s, t: ((col + 0.02 + 0.96 * s) / 8, 1 - (row + 4.98 - 0.96 * t) / 8))


def pane(f, cx, w, z0, z1, depth=0.2):
    """Glass set back in the wall, with its frame and the sides of the opening."""
    hw = w / 2
    flat_glass(f, cx - hw, cx + hw, z0, z1, -depth)
    f.box("paint", cx - 0.025, cx + 0.025, z0, z1, -depth, -depth + 0.05, FRAME)
    f.box("paint", cx - hw, cx + hw, z0 + (z1 - z0) * 0.72, z0 + (z1 - z0) * 0.72 + 0.05, -depth, -depth + 0.05, FRAME)
    c = f.c
    c.patch("plaster", f.at(cx - hw, z0, 0), -f.n * depth, Z * (z1 - z0), "d8d2c4", 9)
    c.patch("plaster", f.at(cx + hw, z0, -depth), f.n * depth, Z * (z1 - z0), "d8d2c4", 9)
    c.patch("plaster", f.at(cx - hw, z1, -depth), f.n * depth, f.u * w, "bdb7aa", 9)
    c.patch("plaster", f.at(cx - hw, z0, 0), f.u * w, -f.n * depth, "d8d2c4", 9)


def shutters(f, cx, w, z0, z1, tint, rng):
    """Louvred shutters folded against the wall, or one left closed."""
    closed = rng.random() < 0.22
    for side in (-1, 1):
        a = cx + side * (w / 4 if closed else w * 0.76)
        out = -0.08 if closed else 0.03
        f.box("shutter", a - w / 4 + 0.01, a + w / 4 - 0.01, z0 + 0.02, z1 - 0.02, out, out + 0.05, tint)


def rail(f, u0, u1, z, out, tint=IRON):
    """Iron railing around a balcony that sticks out by `out`."""
    for h in (0.12, 0.92):
        f.box("metal", u0, u1, z + h, z + h + 0.035, out - 0.05, out - 0.015, tint)
    n = max(4, round((u1 - u0) / 0.16))
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        f.rect("metal", u - 0.009, u + 0.009, z + 0.12, z + 0.95, tint, out - 0.03, 9)
    for u, way in ((u0, 1), (u1, -1)):
        f.c.patch("metal", f.at(u, z + 0.9, 0 if way > 0 else out), f.n * out * way, Z * 0.05, tint, 9)
        f.c.patch("metal", f.at(u, z + 0.9, out if way > 0 else 0), -f.n * out * way, Z * 0.05, tint, 9)


def slab(f, u0, u1, z, out, tint, thick=0.16, round_ends=False):
    """Balcony floor. Round ends are the trademark of Casablanca's 1930s buildings."""
    if not round_ends:
        f.box("plaster", u0, u1, z - thick, z, 0, out, tint, 9, True)
        return [(u0, 0.0), (u0, out), (u1, out), (u1, 0.0)]
    r = min(out, (u1 - u0) / 2)
    line = [(u0 + r - r * math.cos(a), r * math.sin(a)) for a in (math.pi / 2 * i / 5 for i in range(6))]
    line += [(u1 - r + r * math.sin(a), r * math.cos(a)) for a in (math.pi / 2 * i / 5 for i in range(6))]
    for top in (True, False):
        pts = [f.at(u, z if top else z - thick, o) for u, o in line]
        f.c.poly("plaster", pts[::-1] if top else pts, [(u / 3.5, o / 3.5) for u, o in line][::-1 if top else 1], tint)
    return line


def parapet(f, line, z, h, tint):
    """A solid balcony front that follows `line`, with a thin rounded cap."""
    along = 0.0
    for (u0, o0), (u1, o1) in zip(line, line[1:]):
        a, b = f.at(u0, z - 0.16, o0), f.at(u1, z - 0.16, o1)
        d = (b - a).length
        if d < 1e-4:
            continue
        s0, s1 = along / 3.5, (along + d) / 3.5
        along += d
        up = Z * (h + 0.16)
        f.c.poly("plaster", [a, b, b + up, a + up], [(s0, 0), (s1, 0), (s1, h / 3.5), (s0, h / 3.5)], tint)
        f.c.poly("plaster", [b, a, a + up, b + up], [(s1, 0), (s0, 0), (s0, h / 3.5), (s1, h / 3.5)], tint)
        inward = f.n * -0.09
        f.c.poly("plaster", [a + up, b + up, b + up + inward, a + up + inward], [(0, 0)] * 4, "ffffff")


def clothes(f, u0, u1, z, out, rng):
    """Washing on a line."""
    cable(f.c, f.at(u0, z, out), f.at(u1, z, out), 0.05, "d8d8d8", 0.008, 4)
    u = u0 + 0.1
    while u < u1 - 0.5:
        w, h = rng.uniform(0.3, 0.6), rng.uniform(0.45, 0.8)
        tint = rng.choice(["d94f3d", "f2efe6", "4a7fb0", "e3b341", "6b9b72", "c98fa6"])
        for o in (0.012, -0.012):
            f.c.patch("cloth_plain", f.at(u if o > 0 else u + w, z - h, out + o), f.u * (w if o > 0 else -w), Z * h, tint, 9)
        u += w + 0.08


def air_unit(f, u, z):
    f.box("metal", u - 0.38, u + 0.38, z, z + 0.52, 0.06, 0.36, "d5d4cd", 9, True)
    path = [f.at(u - 0.05 + 0.19 * math.cos(a), z + 0.26 + 0.19 * math.sin(a), 0.366) for a in (math.pi / 5 * i for i in range(10))]
    f.c.poly("metal", path, [(0, 0)] * 10, "57575a")


def dish(c, base, turn):
    cylinder(c, base, 0.03, 0.03, 0.6, IRON, 6, "metal")
    n = Vector((math.cos(turn), math.sin(turn), 0.7)).normalized()
    a = n.orthogonal().normalized()
    b = n.cross(a)
    middle = base + Z * 0.75
    edge = [middle + (a * math.cos(k) + b * math.sin(k)) * 0.45 + n * 0.1 for k in (math.pi / 6 * i for i in range(12))]
    for i in range(12):
        tri = [middle, edge[i], edge[(i + 1) % 12]]
        c.poly("metal", tri, [(0, 0)] * 3, "d9d8d2")
        c.poly("metal", tri[::-1], [(0, 0)] * 3, "b9b8b2")


def grocery(f, u0, u1, rng):
    """An open shop with a counter, shelves and an awning. Seen from a moving car, so it is simple."""
    c, h, d = f.c, 3.0, 1.2
    c.patch("paint", f.at(u0, 0, -d), f.u * (u1 - u0), Z * h, "8a8172", 2)
    c.patch("paint", f.at(u0, 0, 0), -f.n * d, Z * h, "9b917f", 2)
    c.patch("paint", f.at(u1, 0, -d), f.n * d, Z * h, "9b917f", 2)
    c.patch("paint", f.at(u0, h, -d), f.n * d, f.u * (u1 - u0), "6e675b", 2)
    packs = ["c8452e", "e0a02a", "2f6f8f", "f0ece0", "3f7d5a", "d98f3c", "7a2f5a", "e6d24f"]
    for shelf in range(3):
        z = 1.05 + shelf * 0.6
        f.box("paint", u0, u1, z - 0.04, z, -d, -d + 0.36, "d8d2c2")
        u = u0 + 0.06
        while u < u1 - 0.3:
            w = rng.uniform(0.16, 0.42)
            f.box("paint", u, u + w, z, z + rng.uniform(0.18, 0.44), -d + 0.05, -d + 0.3, rng.choice(packs))
            u += w + 0.03
    f.box("paint", u0, u1, 0, 0.8, -0.5, 0.12, rng.choice(["35624f", "7d3a2c", "3b5474"]))
    n = max(2, int((u1 - u0) / 0.75))
    for i in range(n):
        at = f.at(u0 + (u1 - u0) * (i + 0.5) / n, 0.8, -0.18)
        c.thing("wicker_basket_02", at, i * 50, 1.35)
        for k in range(4):
            a = k * 1.7 + i
            c.thing(("lemon", "food_pomegranate_01")[i % 2], at + Vector((math.cos(a) * 0.09, math.sin(a) * 0.09, 0.19)), k * 70, 1.25)
    kit.awning(f, u0 - 0.3, u1 + 0.3, h + 0.35, rng.randrange(4), 1.3)


# Sign number -> matching interior.
INSIDE = {2: 3, 3: 2, 4: 1, 5: 2, 6: 4, 7: 6, 8: 5, 9: 3, 10: 0, 11: 2, 12: 4, 13: 3, 14: 1, 15: 7}


def shop_front(f, cx, w, rng, index):
    """Ground floor: a glass front, a rolled-down shutter, or an open grocery."""
    hw, h, c = w / 2, 3.0, f.c
    kind = rng.choice(["glass", "glass", "glass", "closed"]) if index not in (11, 3, 9) else "open"
    if kind == "open":
        grocery(f, cx - hw, cx + hw, rng)
    else:
        f.c.patch("plaster", f.at(cx - hw, 0, 0), -f.n * 0.35, Z * h, "cfc8b8", 9)
        f.c.patch("plaster", f.at(cx + hw, 0, -0.35), f.n * 0.35, Z * h, "cfc8b8", 9)
        f.c.patch("plaster", f.at(cx - hw, h, -0.35), f.n * 0.35, f.u * w, "a9a396", 9)
        if kind == "closed":
            f.rect("shutter", cx - hw, cx + hw, 0, h, rng.choice(["8fa9b5", "a5a79f", "7f9a7d", "b0a58d"]), -0.3, 9)
        else:
            shop_glass(f, cx - hw, cx + hw, 0.45, h, INSIDE.get(index, index % 8), -0.32)
            f.box("paint", cx - hw, cx + hw, 0, 0.45, -0.34, -0.26, rng.choice(["6b2a22", "24483d", "27364d", "57524a"]))
            for i in range(4):
                u = cx - hw + w * i / 3
                f.box("metal", max(cx - hw, u - 0.03), min(cx + hw, u + 0.03), 0, h, -0.32, -0.25, "3a3a3c")
    sign(f, index, cx - min(hw, 1.5), cx + min(hw, 1.5), 3.32, 4.02, 0.14)


def building(c, f, w, floors, style, tint, rng, signs):
    """One building, `w` metres wide, on the wall `f`."""
    if style in ("screen", "tower"):
        return tower(c, f, w, floors, style, rng, signs)
    ground, storey = 4.3, 3.15
    height = ground + floors * storey
    shops = max(1, int(w // 4.2))
    openings = [Rect(w * (i + 0.5) / shops, min(1.75, w / shops / 2 - 0.45), 0, 3.0) for i in range(shops)]
    bays = max(2, int(w // 2.7))
    if style == "deco" and bays % 2 == 0:
        bays += 1
    centre = bays // 2
    size = 1.15 if style != "modern" else 1.7
    spots = []
    for k in range(floors):
        z = ground + k * storey
        for b in range(bays):
            cx = w * (b + 0.5) / bays
            door = style == "balcony" or (style == "deco" and b == centre)
            low = z + (0.12 if door else 0.95)
            spots.append((k, b, cx, low, z + 2.45))
            openings.append(Rect(cx, size / 2, low, z + 2.45))
    f.wall("plaster", 0, w, 0, height, tint, openings, 0.0, 3.2)
    for i in range(shops):
        shop_front(f, w * (i + 0.5) / shops, openings[i].hw * 2, rng, signs.pop(0) if signs else rng.randrange(2, 16))
    colour = rng.choice([BLUE, GREEN, BROWN, "8c8f8c", "f0ece0"])
    for k, b, cx, low, high in spots:
        pane(f, cx, size, low, high)
        if style != "modern" and not (style == "deco" and b == centre):
            shutters(f, cx, size, low, high, colour, rng)
        if style == "deco" and b != centre:
            f.box("plaster", cx - size / 2 - 0.12, cx + size / 2 + 0.12, low - 0.1, low, 0, 0.14, "ffffff")
        if rng.random() < 0.16 and style != "deco":
            air_unit(f, min(max(cx + size * 0.95, 0.5), w - 0.5), low + (0.1 if style == "modern" else 1.5))
    # Ground floor cornice.
    f.box("plaster", 0, w, ground - 0.22, ground, 0, 0.3, "ffffff", 6, True)
    for k in range(floors):
        z = ground + k * storey + 0.1
        if style == "deco":
            cx, hw = w / 2, w / bays * 0.62
            parapet(f, slab(f, cx - hw, cx + hw, z, 1.0, tint, round_ends=True), z, 0.55, tint)
            f.box("plaster", 0, cx - hw, z + storey - 0.32, z + storey - 0.22, 0, 0.07, "ffffff")
            f.box("plaster", cx + hw, w, z + storey - 0.32, z + storey - 0.22, 0, 0.07, "ffffff")
        elif style == "balcony":
            slab(f, 0.5, w - 0.5, z, 0.95, "ece6d8")
            rail(f, 0.5, w - 0.5, z, 0.95)
            if rng.random() < 0.55:
                u = rng.uniform(0.8, max(0.9, w - 4))
                clothes(f, u, u + rng.uniform(1.8, 2.8), z + 1.75, 0.8, rng)
        else:
            f.box("plaster", 0, w, z - 0.12, z + 0.1, 0, 0.12, "ffffff")
    if style == "deco":
        cx, hw = w / 2, w / bays * 0.62
        for u in (cx - hw - 0.2, cx + hw + 0.05):
            f.box("plaster", u, u + 0.16, ground, height + 1.3, 0, 0.28, "ffffff", 6)
        for i, rise in enumerate((1.9, 1.5, 1.1)):
            f.box("plaster", cx - hw - 0.2 - 0.6 * i, cx + hw + 0.2 + 0.6 * i, height, height + rise, -0.3 - 0.02 * i, 0.1 - 0.05 * i, tint, 6)
    if style == "modern":
        for b in range(1, bays):
            u = w * b / bays
            f.box("plaster", u - 0.12, u + 0.12, ground, height, 0, 0.2, tint, 6)
    # Roof edge, side walls above lower neighbours, and what people keep on their roofs.
    f.box("plaster", -0.05, w + 0.05, height, height + 0.75, -0.25, 0.12, "ffffff", 6, True)
    for u, out, across in ((0, -7.0, f.n * 7), (w, 0, f.n * -7)):
        c.patch("plaster", f.at(u, 12.0, out), across, Z * max(0.1, height + 0.7 - 12.0), "e3dccb", 4)
    for i in range(rng.randrange(1, 4)):
        dish(c, f.at(rng.uniform(1, w - 1), height + 0.7, -0.6), rng.uniform(-2.4, -0.7))
    if rng.random() < 0.5:
        cylinder(c, f.at(rng.uniform(2, w - 2), height, -2.2), 0.8, 0.8, 1.9, "4c78a0", 12, "metal")


def tower(c, f, w, floors, style, rng, signs):
    """A new white tower over a glass ground floor, like those around the big avenues."""
    skin, tint, low, high = "perforated" if style == "screen" else "office", "f7f6f2", 5.6, 5.6 + floors * 3.2
    n = max(2, round(w / 3.6))
    for i in range(n):
        u0, u1 = w * i / n, w * (i + 1) / n
        shop_glass(f, u0 + 0.2, u1 - 0.2, 0.1, 3.6, signs[0] % 8 if signs else rng.randrange(8), -1.6)
        f.rect("window", u0 + 0.2, u1 - 0.2, 3.6, low, GLASS, -1.6, 9, lambda s, t: (0.94 + 0.02 * s, 0.03 + 0.02 * t))
        f.box("plaster", u0 - 0.24, u0 + 0.24, 0, low, -1.7, 0.0, "f2efe8", 3)
    f.box("plaster", w - 0.24, w, 0, low, -1.7, 0.0, "f2efe8", 3)
    c.patch("paint", f.at(0, low, -1.7), f.n * 1.7, f.u * w, "cfcac0", 3)
    if signs:
        sign(f, signs.pop(0), w / 2 - 2.6, w / 2 + 2.6, low + 0.2, low + 1.5, 0.12)
    f.box("plaster", -0.02, w + 0.02, low, low + 0.5, 0, 0.1, "ffffff", 4, True)
    f.rect(skin, 0, w, low + 0.5, high, tint, 0.0, 6)
    for u, out, across in ((0, -14.0, f.n * 14), (w, 0, f.n * -14)):
        c.patch(skin, f.at(u, 4.6, out), across, Z * (high - 4.6), "e9e8e4", 7)
    for u in (-0.02, w - 0.5):
        f.box("plaster", u, u + 0.52, low, high + 1.2, -0.2, 0.22, "ffffff", 7)
    f.box("plaster", 0, w, high, high + 1.2, -0.4, 0.22, "ffffff", 6)
    f.box("plaster", w * 0.3, w * 0.7, high, high + 4.0, -7, -3, "e6e3dc", 6)
    cylinder(c, f.at(w * 0.62, high + 4.0, -5), 0.08, 0.03, 6.0, "b9bdc0", 6, "metal")


def skyline(c, x, y, w, d, high, skin):
    """A tower behind the street, seen over the roofs."""
    for o, u, wide in (((x - w / 2, y - d / 2, 0), X, w), ((x + w / 2, y - d / 2, 0), Y, d), ((x - w / 2, y + d / 2, 0), -Y, d)):
        f = Frame(c, o, u)
        f.rect(skin, 0, wide, 12, high, "f1f1ee", 0, 12)
        f.box("plaster", 0, wide, high, high + 1.4, -0.4, 0.2, "ffffff", 12)
    f = Frame(c, (x - w / 4, y - d / 4, 0), X)
    f.box("plaster", 0, w / 2, high, high + 5, -d / 2, 0, "e2e0da", 12)


def ficus(c, x, y, rng, size=1.0):
    """The clipped ficus of Casablanca's avenues, in its square of earth."""
    base = Vector((x, y, KERB))
    flat(c, x - 0.55, x + 0.55, y - 0.55, y + 0.55, "6a4f38", "plaster", KERB + 0.012)
    lean = Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0))
    cylinder(c, base, 0.15 * size, 0.10 * size, 1.5 * size, "8b8378", 9, "plaster", cap=False)
    fork = base + Z * 1.45 * size
    middle = base + lean + Z * 3.25 * size
    for k in range(4):
        a = k * 1.57 + rng.uniform(-0.3, 0.3)
        tip = middle + Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, 0.1)) * size
        side = (tip - fork).cross(Z).normalized() * 0.05
        for flip in (1, -1):
            c.poly("plaster", [fork - side * flip, fork + side * flip, tip + side * 0.4 * flip, tip - side * 0.4 * flip], [(0, 0), (0.05, 0), (0.05, 0.5), (0, 0.5)], "8b8378")
    count = 58
    for k in range(count):
        # Cards spread evenly over a flattened ball, facing outwards with some disorder.
        h = 1 - 2 * (k + 0.5) / count
        a, r = k * 2.39996, math.sqrt(1 - h * h)
        out = Vector((math.cos(a) * r, math.sin(a) * r, h))
        at = middle + Vector((out.x * 1.35, out.y * 1.35, out.z * 1.05)) * size * rng.uniform(0.72, 1.0)
        n = (out + Vector([rng.uniform(-0.55, 0.55) for _ in range(3)])).normalized()
        u = n.orthogonal().normalized()
        v = n.cross(u)
        spin = rng.uniform(0, 6.28)
        u, v = u * math.cos(spin) + v * math.sin(spin), v * math.cos(spin) - u * math.sin(spin)
        s = rng.uniform(0.62, 0.86) * size
        shade = 0.62 + 0.38 * (h * 0.5 + 0.5)
        tint = "".join(f"{int(min(255, t * shade)):02x}" for t in (255, 255, 240))
        round_ = [(out * 0.8 + Z * 0.35 + (u * p + v * q) * 0.25).normalized() for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        c.normals[len(c.faces)] = round_
        c.poly("leaves", [at + (u * p + v * q) * s for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 0), (1, 0), (1, 1), (0, 1)], tint)


def ball(c, x, y, r=0.24):
    """Steel ball that keeps cars off the pavement, in theory."""
    centre, sides, rings = Vector((x, y, KERB + r * 0.85)), 12, 6
    point = lambda i, j: Vector((math.cos(2 * math.pi * i / sides) * math.sin(math.pi * j / rings), math.sin(2 * math.pi * i / sides) * math.sin(math.pi * j / rings), math.cos(math.pi * j / rings)))
    for j in range(rings - 1):
        for i in range(sides):
            k = [point(i, j + 1), point(i + 1, j + 1), point(i + 1, j), point(i, j)]
            if j == 0:
                k = k[:3]
            c.normals[len(c.faces)] = k
            c.poly("steel", [centre + p * r for p in k], [(0, 0)] * len(k), STEEL)


def billboard(c, x, y, index):
    """An invented advertisement on a tall pole, turned slightly to the road."""
    turn = math.radians(8 if x > 0 else -8)
    u = Vector((math.cos(turn), -math.sin(turn), 0))
    base = Vector((x, y, KERB))
    cylinder(c, base, 0.17, 0.15, 4.4, "8e9499", 12, "metal")
    f = Frame(c, base - u * 2.0 + Z * 4.3, u)
    f.box("metal", 0, 4.0, 0, 2.6, -0.32, 0.0, "4a4e52", 9, True)
    col, row_ = index % 2, index // 2
    f.rect("billboards", 0.08, 3.92, 0.08, 2.52, "ffffff", 0.012, 9,
           lambda s, t: ((col + 0.006 + 0.988 * s) / 2, 1 - (row_ + 0.99 - 0.98 * t) / 2))
    back = Frame(c, base + u * 2.0 + Z * 4.3 + f.n * -0.32, -u)
    back.rect("metal", 0, 4.0, 0, 2.6, "6d7276", 0.002, 9)


def row(c, side, y0, plan, rng, signs):
    y = y0
    for w, floors, style in plan:
        f = Frame(c, (-FACE, y, KERB), Y) if side < 0 else Frame(c, (FACE, y + w, KERB), -Y)
        building(c, f, w, floors, style, rng.choice(WHITES), rng, signs)
        y += w


def road(c, y0=0.0, y1=LENGTH, x0=-ROAD, x1=ROAD):
    c.patch("asphalt", Vector((x0, y0, 0)), X * (x1 - x0), Y * (y1 - y0), "ffffff", 3.5)


def flat(c, x0, x1, y0, y1, tint=LINE, mat="paint", z=0.012):
    c.patch(mat, Vector((x0, y0, z)), X * (x1 - x0), Y * (y1 - y0), tint, 9)


def lanes(c, y0=0.0, y1=LENGTH):
    """Dashes repeat every 6 m, so they run on from one chunk to the next."""
    y = math.ceil(y0 / 6) * 6
    while y + 3 <= y1 + 0.01:
        for x in (-LANE, 0.0, LANE):
            flat(c, x - 0.07, x + 0.07, y, y + 3)
        y += 6
    for x in (-ROAD + 0.35, ROAD - 0.35):
        flat(c, x - 0.05, x + 0.05, y0, y1, "bdb9ae")


def sidewalk(c, side, y0, y1):
    """Pavement with the red and white kerb that nobody respects."""
    a, b = sorted((side * ROAD, side * (FACE + 0.6)))
    c.patch("sidewalk", Vector((a, y0, KERB)), X * (b - a), Y * (y1 - y0), "ffffff", 2.4)
    n = round((y1 - y0) / 1.5)
    for i in range(n):
        y = y0 + (y1 - y0) * i / n
        d = (y1 - y0) / n
        tint = RED if i % 2 else KERB_WHITE
        x = side * ROAD
        face = (Vector((x, y + d, 0)), Y * -d) if side > 0 else (Vector((x, y, 0)), Y * d)
        c.patch("plaster", face[0], face[1], Z * KERB, tint, 9)
        c.patch("plaster", Vector((min(x, x + side * 0.22), y, KERB + 0.004)), X * 0.22, Y * d, tint, 9)


def lamp(c, x, y):
    way = -1 if x > 0 else 1
    base = Vector((x, y, KERB))
    cylinder(c, base, 0.14, 0.11, 0.8, "4d5a55", 8, "metal")
    cylinder(c, base + Z * 0.8, 0.065, 0.045, 6.4, "4d5a55", 8, "metal")
    for a, b in (((0, 7.1), (1.1, 7.7)), ((1.1, 7.7), (2.2, 7.75))):
        cable(c, base + Vector((way * a[0], 0, a[1])), base + Vector((way * b[0], 0, b[1])), 0, "4d5a55", 0.04, 1)
    f = Frame(c, base + Vector((way * 2.2 - 0.35, -0.12, 7.68)), X)
    f.box("metal", 0, 0.7, 0, 0.12, -0.24, 0, "9da29d", 9, True)


def traffic_light(c, x, y, lit):
    # One head hangs over the road on an arm, one stands at eye level.
    way = -1 if x > 0 else 1
    base = Vector((x, y, KERB))
    cylinder(c, base, 0.09, 0.07, 5.9, "5b6266", 10, "metal", cap=False)
    cable(c, base + Z * 5.7, base + Vector((way * 4.4, 0, 6.05)), 0, "5b6266", 0.05, 1)
    light_head(c, base + Vector((way * 4.4, 0, 2.62)), lit)
    light_head(c, base, lit)


def light_head(c, base, lit):
    f = Frame(c, base + Vector((-0.16, -0.12, 2.5)), X)
    f.box("metal", 0, 0.32, 0, 0.95, -0.2, 0.0, "1f2123", 9, True)
    for i, tint in enumerate(("2fae5a", "e0a02a", "d5281e")):
        k = [f.at(0.16 + 0.1 * math.cos(a), 0.18 + 0.29 * i + 0.1 * math.sin(a), 0.012) for a in (math.pi / 5 * j for j in range(10))]
        c.poly("lamp" if i == lit else "paint", k, [(0, 0)] * 10, tint if i == lit else "3b3b3b")


def bin_(c, x, y):
    cylinder(c, Vector((x, y, KERB)), 0.24, 0.29, 0.85, "2f6b4a", 10, "metal")
    c.thing("trashbag", (x + 0.5, y + 0.2, KERB), x * 40, 1.0)
    c.thing("trashbag", (x + 0.35, y - 0.45, KERB), y * 30, 0.8)


def terrace(c, x, y, pattern):
    base = Vector((x, y, KERB))
    umbrella(c, base, pattern, 1.3, 2.4)
    c.thing("small_wooden_table_01", base, y * 20, (0.9, 1.2, 1.3))
    for a in (20, 160, 265):
        k = math.radians(a)
        c.thing("plastic_monobloc_chair_01", base + Vector((math.cos(k) * 0.85, math.sin(k) * 0.75, 0)), a + 90)


def boulevard(seed, plan, signs, extras, trees=(), towers=(), balls=0):
    rng = random.Random(seed)
    c = Chunk()
    road(c)
    lanes(c)
    for side in (-1, 1):
        sidewalk(c, side, 0, LENGTH)
        row(c, side, 0, plan[side], rng, signs)
    for y in (6, 36):
        lamp(c, ROAD + 0.55, y)
        lamp(c, -ROAD - 0.55, y + 15)
    for kind, x, y, *more in extras:
        {"bin": bin_, "terrace": terrace, "billboard": billboard}[kind](c, x, y, *more)
    for x, y, w, d, high, skin in towers:
        skyline(c, x, y, w, d, high, skin)
    for x, y in trees:
        ficus(c, x, y, rng, rng.uniform(0.92, 1.12))
    y = 1.5
    while balls and y < LENGTH:
        if all(abs(y - k[2]) > 1.2 for k in extras):
            ball(c, balls * (ROAD + 0.55), y)
        y += 3.0
    # Patches where the road was dug up and closed again.
    for _ in range(4):
        x, y = rng.uniform(-6, 4), rng.uniform(3, 54)
        flat(c, x, x + rng.uniform(0.8, 2.2), y, y + rng.uniform(1.0, 3.5), rng.choice(["b9b6b1", "8f8d8a", "d2cfca"]), "asphalt", 0.007)
        cylinder(c, Vector((rng.choice((-3.0, 0.6, 4.2)), y + 4, 0.0)), 0.36, 0.36, 0.012, "3a3936", 14, "metal")
    return c


def crossroads(seed, signs):
    """A side street with tram rails, zebra crossings and lights that few people look at."""
    rng = random.Random(seed)
    c = Chunk()
    south, north, reach = 20.0, 40.0, 46.0
    road(c, 0, south)
    road(c, north, LENGTH)
    road(c, south, north, -reach, reach)
    lanes(c, 0, 14)
    lanes(c, 48, LENGTH)
    for side in (-1, 1):
        sidewalk(c, side, 0, south - 2.5)
        sidewalk(c, side, north + 2.5, LENGTH)
        row(c, side, 0, [(9, 5, "balcony"), (6.6, 5, "deco")], rng, signs)
        row(c, side, 44.4, [(6.6, 5, "deco"), (9, 6, "modern")] if side < 0 else [(15.6, 12, "tower")], rng, signs)
        ficus(c, side * 8.8, 4.0, rng)
        ficus(c, side * 8.8, 54.0, rng)
        for y in (43.2, 45.0, 46.8, 48.6, 50.4):
            ball(c, side * (ROAD + 0.55), y)
        # Pavements and buildings along the side street.
        a, b = sorted((side * ROAD, side * reach))
        c.patch("sidewalk", Vector((a, south - 2.5, KERB)), X * (b - a), Y * 2.5, "ffffff", 3)
        c.patch("sidewalk", Vector((a, north, KERB)), X * (b - a), Y * 2.5, "ffffff", 3)
        c.patch("sidewalk", Vector((a, 15.6, KERB)), X * (b - a), Y * 1.95, "ffffff", 3)
        c.patch("sidewalk", Vector((a, north + 2.5, KERB)), X * (b - a), Y * 1.9, "ffffff", 3)
        c.patch("plaster", Vector((b, south, 0)), X * (a - b), Z * KERB, KERB_WHITE, 9)
        c.patch("plaster", Vector((a, north, 0)), X * (b - a), Z * KERB, KERB_WHITE, 9)
        for wide, floors, style, off in ((10, 5, "deco", 0), (11, 4, "balcony", 10), (12, 6, "modern", 21)):
            u = FACE + off
            # The far side of the street faces the player, the near side faces away.
            near = Frame(c, ((-u if side < 0 else u + wide), 15.6, KERB), -X)
            far = Frame(c, ((-u - wide if side < 0 else u), 44.4, KERB), X)
            building(c, far, wide, floors, style, rng.choice(WHITES), rng, signs)
            near.wall("plaster", 0, wide, 0, 4.3 + floors * 3.15, "efe9db", (), 0, 5)
        # The side street ends on a house.
        end = Frame(c, (-reach, 14, KERB), Y) if side < 0 else Frame(c, (reach, 46, KERB), -Y)
        building(c, end, 32, 6, "modern", WHITES[1], rng, signs)
        traffic_light(c, side * (ROAD + 0.4), south - 3.2, 2)
        lamp(c, side * (ROAD + 0.55), north + 5)
    # Zebra crossings, worn by the traffic.
    for y in (south - 5.0, north + 2.0):
        for i in range(14):
            x = -ROAD + 0.35 + i * 1.0
            flat(c, x, x + 0.5, y, y + 3.0, "c4c0b5")
    flat(c, -ROAD + 0.4, ROAD - 0.4, south - 6.2, south - 5.8)
    # Two tram tracks set in pale concrete, and their wires.
    for y in (26.5, 31.0):
        flat(c, -reach, reach, y - 0.35, y + 1.85, "a7a49c", "plaster", 0.008)
        for r in (0.0, 1.435):
            flat(c, -reach, reach, y + r, y + r + 0.07, "8b8d90", "metal", 0.016)
            flat(c, -reach, reach, y + r + 0.07, y + r + 0.12, "1c1c1c", "paint", 0.014)
        cable(c, Vector((-reach, y + 0.75, 5.7)), Vector((reach, y + 0.75, 5.7)), 0.15, IRON, 0.014, 12)
    for x in (-ROAD - 1.2, ROAD + 1.2):
        cylinder(c, Vector((x, 24.6, 0)), 0.1, 0.08, 6.4, "4d5a55", 8, "metal")
        cable(c, Vector((x, 24.6, 6.0)), Vector((x, 33.0, 6.0)), 0.0, "4d5a55", 0.035, 1)
    return c


CHUNKS = {
    "boulevard_a": lambda: boulevard(5, {-1: [(13, 5, "deco"), (16, 4, "balcony"), (12, 7, "modern"), (19, 3, "deco")],
                                         1: [(17, 3, "balcony"), (14, 6, "deco"), (18, 13, "screen"), (11, 4, "balcony")]},
                                     [2, 3, 6, 4, 8, 7, 5, 9, 10, 12, 13, 14, 15, 2, 9],
                                     [("terrace", -9.6, 5.0, 1), ("terrace", -9.6, 8.6, 1), ("bin", 7.8, 27.0), ("bin", -7.8, 44.0), ("billboard", 9.3, 35.5, 2)],
                                     [(-8.7, 20), (-8.7, 32), (8.7, 5), (8.7, 18), (8.7, 54)], [(-34, 40, 18, 16, 62, "office"), (36, 12, 16, 16, 48, "office")], 1),
    "boulevard_b": lambda: boulevard(12, {-1: [(18, 11, "tower"), (13, 5, "deco"), (17, 3, "balcony"), (12, 6, "deco")],
                                          1: [(12, 6, "deco"), (19, 4, "balcony"), (13, 3, "modern"), (16, 6, "deco")]},
                                      [13, 9, 10, 15, 4, 12, 3, 8, 6, 2, 14, 7, 5, 3, 10],
                                      [("terrace", 9.6, 24.0, 2), ("terrace", 9.6, 27.6, 2), ("bin", -7.8, 12.0), ("billboard", -9.3, 22.0, 1)],
                                      [(-8.7, 7), (-8.7, 44), (-8.7, 56), (8.7, 6), (8.7, 34), (8.7, 52)], [(35, 34, 17, 17, 66, "perforated"), (-36, 52, 18, 14, 44, "office")], -1),
    "market": lambda: boulevard(27, {-1: [(15, 4, "balcony"), (12, 5, "deco"), (15, 3, "balcony"), (18, 6, "modern")],
                                     1: [(14, 4, "balcony"), (16, 5, "modern"), (13, 5, "deco"), (17, 4, "balcony")]},
                                 [11, 8, 15, 3, 11, 6, 9, 10, 11, 5, 7, 15, 11, 12, 3],
                                 [("bin", -7.8, 30.0), ("bin", 7.8, 56.0), ("billboard", -9.3, 41.0, 0)],
                                 [(-8.7, 6), (-8.7, 14), (-8.7, 54), (8.7, 14), (8.7, 39)], [(-35, 24, 16, 16, 54, "perforated"), (34, 50, 18, 16, 58, "office")]),
    "crossroads": lambda: crossroads(41, [4, 5, 13, 2, 7, 3, 14, 6, 9, 12, 10, 8, 15, 5, 13, 4, 2, 14] + [6, 7, 8, 9] * 12),
}
for name in NAMES or CHUNKS:
    export(name, CHUNKS[name](), OUT)
