"""Builds the big square of Marrakech at dusk, for the card game of the fourth round.

blender -b --factory-startup -P build_jemaa.py -- <project folder>

The table is at the origin, Simo sits at -y, the other player at +y, z up.
After the owner's picture (only looked at): dark paving, green tents with bulbs under them, heaps
of fruit, long low red buildings with lit shops, trees, and a tower far away.
Whatever stands in the light of the bulbs uses a "_lit" material, which glows a little: hundreds
of bulbs for the price of none.
"""
import math
import pathlib
import random
import sys

from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(sys.argv[sys.argv.index("--") + 1])
import build_medina as kit
import souk

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
OUT = ROOT / "maps/jemaa/models"
GREEN_TENT = ["1d6b50", "1a5f49", "24775a", "205a4c"]
RED_WALL = ["b9674e", "b0604a", "c0705a", "a85a48"]
FRUIT = ["e8821e", "d8a11c", "c8341e", "7d9a2c", "e0b93a", "b8481e"]


def lit(c, first):
    """Everything drawn since `first` stands in the light of the bulbs."""
    for i in range(first, len(c.mats)):
        if c.mats[i] in ("wares", "paint", "goods", "cloth_plain", "plaster", "wood"):
            c.mats[i] += "_lit"


def two_sided(c, mat, points, tint, under=None):
    uv = [(p.x + p.y, p.z + p.y * 0.4) for p in points]
    c.poly(mat, points, uv, tint)
    c.poly(under or mat, points[::-1], uv[::-1], tint)


def bulb(c, at, r=0.045):
    kit.cylinder(c, at, r * 0.5, r, r, "ffffff", 6, "bulb", cap=False)
    kit.cylinder(c, at + Z * r, r, r * 0.4, r * 1.1, "ffffff", 6, "bulb", cap=False)


def heap(c, centre, r, tint, rng, size=0.075):
    near = centre.length < 13
    size = size if near else size * 1.35
    """A pyramid of oranges, dates or lemons: small rough balls on a cone."""
    kit.cylinder(c, centre, r, r * 0.25, r * 0.75, tint, 12, "paint")
    for ring in range(5):
        k = 1 - ring / 5.5
        n = max(4, int(r * k * 6.3 / (size * 1.9)))
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * (ring % 2)) / n
            p = centre + Vector((math.cos(a) * r * k, math.sin(a) * r * k, r * 0.75 * (ring / 5.0)))
            shade = tint if rng.random() < 0.7 else rng.choice(FRUIT)
            kit.cylinder(c, p, size * 0.75, size, size * 0.6, shade, 8 if near else 5, "paint", cap=False)
            kit.cylinder(c, p + Z * size * 0.6, size, size * 0.35, size * 0.75, shade, 8 if near else 5, "paint")


def tent(c, at, turn, rng, kind, wide=4.4, deep=3.0):
    """A stall of the square: four poles, a green roof that glows from below, a counter, bulbs."""
    u = Vector((math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
    f = kit.Frame(c, Vector(at) - u * wide / 2, u)
    tint, low, high = rng.choice(GREEN_TENT), 2.35, 3.0
    for a in (0.05, wide - 0.05):
        for out in (0.0, -deep):
            f.box("paint", a - 0.03, a + 0.03, 0, low, out - 0.03, out + 0.03, "6f7470")
    n = 8
    ridge = -deep / 2
    for i in range(n):
        a, b = wide * i / n - 0.12 * (i == 0), wide * (i + 1) / n + 0.12 * (i == n - 1)
        for edge in (0.25, -deep - 0.25):
            low_a, low_b, top_a, top_b = f.at(a, low, edge), f.at(b, low, edge), f.at(a, high, ridge), f.at(b, high, ridge)
            sag = Z * -0.09
            mid_a, mid_b = (low_a + top_a) / 2 + sag, (low_b + top_b) / 2 + sag
            order = (lambda q: q) if edge > 0 else (lambda q: q[::-1])
            for q in ([low_a, low_b, mid_b, mid_a], [mid_a, mid_b, top_b, top_a]):
                two_sided(c, "cloth_plain", order(q), tint, "cloth_plain_lit")
            hang = [f.at((a + b) / 2, low - 0.30, edge), f.at(b, low - 0.22, edge), low_b, low_a, f.at(a, low - 0.22, edge)]
            two_sided(c, "cloth_plain", hang, tint if i % 2 else "e8e2d0", "cloth_plain_lit")
    for a, side in ((0, 1), (wide, -1)):
        q = [f.at(a, low, -deep - 0.25), f.at(a, low, 0.25), f.at(a, high, ridge)]
        two_sided(c, "cloth_plain", q, tint, "cloth_plain_lit")
    for i in range(7):
        bulb(c, f.at(wide * (i + 0.5) / 7, low - 0.12, 0.05))
    first = len(c.mats)
    if kind == "fruit":
        f.box("wood", 0.1, wide - 0.1, 0, 0.62, -0.9, 0.0, kit.CEDAR)
        for i in range(5):
            souk.tray(f, 0.12 + i * 0.83, 0.92 + i * 0.83, 0.72, 1.35, -1.0, 0.0, ("oranges", "tomatoes", "oranges", "greens", "oranges")[i], rng)
    elif kind == "juice":
        f.box("paint", 0.1, wide - 0.1, 0, 1.0, -0.9, 0.0, "e9e2d0")
        f.rect("paint", 0.1, wide - 0.1, 0.2, 0.8, "d8761e", 0.01)
        for i in range(5):
            heap(c, f.at(0.55 + i * 0.82, 1.0, -0.42), 0.34, "ee861c" if i % 2 else "e8a024", rng)
    elif kind == "spices":
        order = rng.sample(souk.SPICES, 8)
        for i in range(6):
            souk.drum(f, 0.45 + i * 0.7, -0.3, 0.31, 0.45, order[i])
        for i in range(6):
            souk.drum(f, 0.45 + i * 0.7, -0.98, 0.31, 0.85, order[(i + 3) % 8])
    elif kind == "food":
        # Benches around a counter with steaming pots and bowls.
        f.box("paint", 0.1, wide - 0.1, 0, 0.86, -1.0, -0.1, "e6e0d2")
        f.rect("paint", 0.1, wide - 0.1, 0.12, 0.72, "a8321e", -0.09)
        f.box("wood", 0.2, wide - 0.2, 0.40, 0.46, 0.35, 0.65, kit.CEDAR, bottom=True)
        for a in (0.4, wide - 0.4):
            f.box("wood", a - 0.04, a + 0.04, 0, 0.40, 0.42, 0.58, kit.WALNUT)
        for i in range(5):
            souk.tajine(f, 0.55 + i * 0.82, 0.86, -0.35, ("b8562c", "8a3d22", "c77a3a")[i % 3], 1.1)
        for i in range(3):
            c.thing("brass_pot_0%d" % (1 + i % 2), f.at(0.9 + i * 1.25, 0.86, -0.8), i * 70, 1.0)
        f.rect("plaster", 0.05, wide - 0.05, 0.0, 2.3, "e6d6b8", -deep + 0.05)
    else:
        for a in (0.55, 1.65, 2.75, 3.85):
            souk.garments(f, a, 2.2, rng, 0.9)
        souk.back_wall(f, 0.0, wide, 0.3, 2.3, -deep + 0.4, ["textile_a", "textile_b"] if "textile_a" in souk.CELLS else [list(souk.CELLS)[0]], "ffffff")
        f.box("wood", 0.1, wide - 0.1, 0, 0.6, -0.8, -0.1, kit.CEDAR)
    lit(c, first)


def parasol(c, at, rng, r=1.7):
    """A big green umbrella with heaps of fruit under it, on the ground."""
    at, n, tint = Vector(at), 8, rng.choice(GREEN_TENT)
    kit.cylinder(c, at, 0.03, 0.03, 2.75, "d8d2c4", 8)
    ring = [Vector((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0)) for i in range(n + 1)]
    for i in range(n):
        p, q, top = at + ring[i] * r + Z * 2.15, at + ring[i + 1] * r + Z * 2.15, at + Z * 2.8
        two_sided(c, "cloth_plain", [p, q, top], tint, "cloth_plain_lit")
        two_sided(c, "cloth_plain", [p - Z * 0.16, q - Z * 0.16, q, p], tint, "cloth_plain_lit")
    bulb(c, at + Vector((0.12, 0.0, 2.05)), 0.07)
    first = len(c.mats)
    for i in range(6):
        k = i * math.pi / 3 + 0.3
        base = at + Vector((math.cos(k) * 0.95, math.sin(k) * 0.95, 0))
        kit.cylinder(c, base, 0.36, 0.44, 0.20, "a98d62", 14, "cloth_plain")
        heap(c, base + Z * 0.20, 0.38, FRUIT[(i + int(at.x)) % len(FRUIT)], rng, 0.07)
    lit(c, first)


def long_house(c, at, turn, wide, high, rng):
    """The long low red buildings around the square: lit shops below, a terrace above."""
    u = Vector((math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
    f = kit.Frame(c, Vector(at) - u * wide / 2, u)
    tint, n = rng.choice(RED_WALL), max(2, round(wide / 4.4))
    step = wide / n
    doors = [kit.Rect(step * (i + 0.5), step * 0.40, 0, 2.7) for i in range(n)]
    f.wall("plaster", 0, wide, 0, 3.7, tint, doors, step=2.5)
    names = [k for k in souk.CELLS if souk.CELLS[k][4] > 0.45]
    for i in range(n):
        a, b = step * (i + 0.1), step * (i + 0.9)
        first = len(c.mats)
        f.rect("plaster", a, b, 0, 2.7, "e8c89a", -1.6, 3)
        for edge, way in ((a, 1), (b, -1)):
            o = f.at(edge, 0, -1.6 if way > 0 else 0.0)
            c.patch("plaster", o if way < 0 else f.at(edge, 0, 0), -f.n * 1.6 if way > 0 else -f.n * 1.6, Z * 2.7, "e0b98a", 3)
            c.patch("plaster", f.at(edge, 0, -1.6), f.n * 1.6, Z * 2.7, "e0b98a", 3)
        souk.back_wall(f, a, b, 0.4, 2.3, -1.55, rng.sample(names, min(4, len(names))), "ffffff")
        f.box("wood", a, b, 0, 0.8, -0.9, -0.1, kit.CEDAR)
        for k in range(4):
            u0 = a + (b - a) * (k + 0.1) / 4
            souk.tray(f, u0, u0 + (b - a) * 0.21, 0.86, 1.3, -0.9, -0.1, rng.choice(["oranges", "tomatoes", "greens"]), rng)
        lit(c, first)
        for k in range(3):
            bulb(c, f.at(a + (b - a) * (k + 0.5) / 3, 2.45, 0.1), 0.06)
        souk.canvas(f, a - 0.15, b + 0.15, 3.3, rng.choice(GREEN_TENT + ["a8323a", "c9a25a"]), rng, 1.3)
    f.box("plaster", -0.1, wide + 0.1, 3.7, 3.9, -0.3, 0.12, "c9806a")
    back = -4.0
    f.rect("plaster", 0, wide, 3.9, high, tint, back, 2.5)
    f.box("plaster", 0, wide, 3.9, 4.8, -0.25, 0.0, tint, 3)
    for i in range(int(wide / 1.1)):
        f.box("plaster", 1.1 * i + 0.2, 1.1 * i + 0.8, 4.8, 5.1, -0.25, 0.0, tint)
    for i in range(int(wide / 3.2)):
        a = 1.6 + i * 3.2
        warm = rng.random() < 0.6
        f.rect("window_warm" if warm else "paint", a - 0.45, a + 0.45, 5.0, min(high - 0.4, 6.4), "ffffff" if warm else kit.DARK, back + 0.03, 9)
        f.box("plaster", a - 0.6, a + 0.6, min(high - 0.4, 6.4), min(high - 0.4, 6.4) + 0.12, back, back + 0.2, "d0917c")
    f.box("plaster", -0.05, wide + 0.05, high, high + 0.25, back - 0.2, back + 0.1, "c9806a")
    for a, flip in ((0, 1), (wide, -1)):
        o = f.at(a, 0, 0) if flip < 0 else f.at(a, 0, -8)
        c.patch("plaster", o, f.n * (8 if flip > 0 else -8), Z * 3.9, tint, 3)
        o = f.at(a, 3.9, back) if flip < 0 else f.at(a, 3.9, -8)
        c.patch("plaster", o, f.n * (4 if flip > 0 else -4), Z * (high - 3.9), tint, 3)


def tree(c, base, rng, r=3.0, high=7.0, leaves=650):
    base = Vector(base)
    kit.cylinder(c, base, 0.28, 0.16, high - r * 0.6, "4a3a2c", 7, cap=False)
    middle = base + Z * high
    for i in range(leaves):
        a, h = i * 2.39996, 1 - 2 * (i + 0.5) / leaves
        out = Vector((math.cos(a) * math.sqrt(1 - h * h), math.sin(a) * math.sqrt(1 - h * h), h))
        bump = 0.78 + 0.22 * math.sin(a * 0.7 + base.x) * math.cos(h * 5 + base.y)
        at = middle + Vector((out.x, out.y, out.z * 0.72)) * r * bump * rng.uniform(0.75, 1.04)
        side = (out.cross(Z) if abs(out.z) < 0.95 else X).normalized()
        side = (side + Vector((rng.uniform(-.7, .7), rng.uniform(-.7, .7), rng.uniform(-.7, .7)))).normalized() * r * 0.10
        up = (Z * 0.6 + out * 0.4 + Vector((rng.uniform(-.6, .6), rng.uniform(-.6, .6), 0))).normalized() * r * 0.13
        tint = rng.choice(["2c4426", "35502a", "27391f", "3c5a2e"])
        for face in ([at - side, at - up * 0.7, at + side, at + up], [at + up, at + side, at - up * 0.7, at - side]):
            c.normals[len(c.faces)] = [out] * 4
            c.poly("paint", face, [(0, 0)] * 4, tint)


def lamp_post(c, at, high=3.1):
    """Iron post with a square lantern, as on the terraces around the square."""
    at = Vector(at)
    kit.cylinder(c, at, 0.13, 0.09, 0.35, kit.IRON, 10)
    kit.cylinder(c, at + Z * 0.35, 0.045, 0.035, high - 0.35, kit.IRON, 8)
    for z, half in ((0.0, 0.10), (0.36, 0.17)):
        f = kit.Frame(c, at + Z * (high + z) - X * half + Y * -half, X)
        f.box("paint", 0, half * 2, 0, 0.03, -half * 2, 0, kit.IRON, bottom=True)
    kit.cylinder(c, at + Z * (high + 0.03), 0.12, 0.19, 0.33, "ffffff", 4, "bulb", cap=False)
    for i in range(4):
        a = i * math.pi / 2
        kit.cylinder(c, at + Z * (high + 0.02) + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, 0)), 0.012, 0.012, 0.35, kit.IRON, 4, cap=False)
    kit.cylinder(c, at + Z * (high + 0.39), 0.24, 0.02, 0.2, kit.IRON, 4)


def round_table(c, r=0.68, high=0.62):
    """Cedar, with a black cloth let into it so that the cards read well."""
    kit.cylinder(c, Vector((0, 0, 0)), 0.30, 0.10, 0.12, kit.WALNUT, 16, "wood", cap=True)
    kit.cylinder(c, Vector((0, 0, 0.10)), 0.075, 0.075, high - 0.16, kit.WALNUT, 12, "wood", cap=False)
    kit.cylinder(c, Vector((0, 0, high - 0.10)), r * 0.72, r, 0.04, kit.CEDAR, 48, "wood", cap=False)
    kit.cylinder(c, Vector((0, 0, high - 0.06)), r, r, 0.055, kit.CEDAR, 48, "wood", cap=False)
    n = 48
    ring = [Vector((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0)) for i in range(n + 1)]
    for i in range(n):
        p, q = ring[i], ring[i + 1]
        for r0, r1, z0, z1, mat, tint in ((r, r - 0.02, -0.005, 0.004, "wood", kit.CEDAR), (r - 0.02, r - 0.075, 0.004, 0.004, "wood", "b8804a"), (r - 0.075, r - 0.085, 0.004, 0.0, "paint", kit.BRASS)):
            q4 = [p * r0 + Z * (high + z0), q * r0 + Z * (high + z0), q * r1 + Z * (high + z1), p * r1 + Z * (high + z1)]
            c.normals[len(c.faces)] = [Z] * 4
            c.poly(mat, q4, [(i / 6, 0), ((i + 1) / 6, 0), ((i + 1) / 6, 0.05), (i / 6, 0.05)], tint)
        for k in range(3):
            r0, r1 = (r - 0.085) * (3 - k) / 3, (r - 0.085) * (2 - k) / 3
            pts = [p * r0 + Z * high, q * r0 + Z * high, q * r1 + Z * high, p * r1 + Z * high][:4 if r1 > 0 else 3]
            c.normals[len(c.faces)] = [Z] * len(pts)
            c.poly("cloth_plain", pts, [(v.x * 3, v.y * 3) for v in pts], "0a0b10")


def thread(c, points, wide, z, tint):
    """A closed line sewn on the cloth of the table: corners in the flat, joined without gaps."""
    n, inner, outer = len(points), [], []
    for i, p in enumerate(points):
        a, b = (p - points[i - 1]).normalized(), (points[(i + 1) % n] - p).normalized()
        side = Vector((a.y + b.y, -a.x - b.x, 0)).normalized()
        reach = wide * 0.5 / max(0.35, side.dot(Vector((a.y, -a.x, 0))))
        inner.append(p - side * reach + Z * z)
        outer.append(p + side * reach + Z * z)
    for i in range(n):
        k = (i + 1) % n
        c.normals[len(c.faces)] = [Z] * 4
        c.poly("cloth_plain", [outer[i], outer[k], inner[k], inner[i]], [(0, 0), (0.1, 0), (0.1, 0.02), (0, 0.02)], tint)


def embroidery(c, r=0.58, high=0.62):
    """Two fine gold threads near the edge of the black cloth, nothing where the cards lie."""
    ring = lambda size: [Vector((math.cos(2 * math.pi * i / 64), math.sin(2 * math.pi * i / 64), 0)) * size for i in range(64)]
    thread(c, ring(r - 0.012), 0.004, high + 0.0008, "a8823a")
    thread(c, ring(r - 0.022), 0.002, high + 0.0008, "a8823a")


def stool(c, at, high=0.44):
    at = Vector(at)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        kit.cylinder(c, at + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, 0)), 0.02, 0.022, high - 0.08, kit.WALNUT, 6, "wood", cap=False)
    kit.cylinder(c, at + Z * (high - 0.09), 0.20, 0.215, 0.04, kit.CEDAR, 20, "wood")
    kit.cylinder(c, at + Z * (high - 0.05), 0.20, 0.205, 0.035, "8a2430", 20, "cloth_plain", cap=False)
    kit.cylinder(c, at + Z * (high - 0.015), 0.205, 0.15, 0.02, "8a2430", 20, "cloth_plain")


def tube(c, a, b, r0, r1, tint, sides=8):
    """A straight piece of pipe between two places."""
    way = (b - a).normalized()
    side = way.cross(Z if abs(way.z) < 0.9 else X).normalized()
    up = side.cross(way)
    ring = [side * math.cos(2 * math.pi * i / sides) + up * math.sin(2 * math.pi * i / sides) for i in range(sides + 1)]
    for p, q in zip(ring, ring[1:]):
        c.normals[len(c.faces)] = [q, p, p, q]
        c.poly("brass", [a + q * r0, a + p * r0, b + p * r1, b + q * r1], [(0, 0)] * 4, "e6dcc6")


def teapot(c, at):
    """The silver teapot of the mint tea: round belly, high lid, curved spout and handle."""
    rows = [(0.045, 0.0), (0.075, 0.03), (0.085, 0.07), (0.070, 0.115), (0.045, 0.14), (0.048, 0.15), (0.035, 0.175), (0.012, 0.195), (0.014, 0.205), (0.0, 0.225)]
    for (r0, z0), (r1, z1) in zip(rows, rows[1:]):
        kit.cylinder(c, at + Z * z0, r0, r1, z1 - z0, "e6dcc6", 16, "brass", cap=False)
    for way, pts, r in ((-1, [(0.07, 0.05), (0.12, 0.075), (0.145, 0.12), (0.175, 0.15)], 0.014), (1, [(0.055, 0.13), (0.115, 0.135), (0.13, 0.09), (0.075, 0.045)], 0.007)):
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            tube(c, at + Vector((way * x0, 0, z0)), at + Vector((way * x1, 0, z1)), r, r * 0.88, "e6dcc6")


def square():
    """In pieces, so that what is out of the picture costs nothing, and only the table throws shadows."""
    parts, rng = {n: kit.Chunk() for n in ("table", "ground", "stalls_near", "stalls_far", "stalls_back", "houses", "houses_back")}, random.Random(204)
    c = parts["ground"]
    # The ground: small stones near the table, larger pieces far away.
    c.patch("paving", Vector((-12, -12, 0)), X * 24, Y * 24, "8d8580", 1.5)
    for o, a, b in (((-60, -40, 0), 120, 28), ((-60, 12, 0), 120, 58), ((-60, -12, 0), 48, 24), ((12, -12, 0), 48, 24)):
        c.patch("paving", Vector(o), X * a, Y * b, "7d7672", 6)
    # The table, on a rug.
    c = parts["table"]
    rows = [[Vector((x * 0.275 - 1.65, y * 0.3 - 1.35, 0.012 + 0.006 * math.sin(x * 1.7 + y))) for x in range(13)] for y in range(10)]
    c.cloth(3, rows, "7a6f69")
    round_table(c)
    embroidery(c)
    for y in (-0.88, 0.96):
        stool(c, (0, y, 0.01))
    # Tea beside the table.
    kit.cylinder(c, Vector((1.02, 0.35, 0.01)), 0.17, 0.05, 0.05, kit.WALNUT, 14, "wood")
    kit.cylinder(c, Vector((1.02, 0.35, 0.05)), 0.03, 0.03, 0.42, kit.WALNUT, 10, "wood", cap=False)
    kit.cylinder(c, Vector((1.02, 0.35, 0.46)), 0.24, 0.27, 0.025, "b9a06a", 32, "brass")
    kit.cylinder(c, Vector((1.02, 0.35, 0.485)), 0.262, 0.274, 0.014, "d8bf82", 32, "brass", cap=False)
    teapot(c, Vector((1.02, 0.42, 0.485)))
    for x, y in ((0.90, 0.24), (1.03, 0.20), (1.15, 0.28)):
        kit.cylinder(c, Vector((x, y, 0.485)), 0.020, 0.026, 0.075, "c9a24a", 10, "paint")
        kit.cylinder(c, Vector((x, y, 0.55)), 0.024, 0.026, 0.012, "3c7a44", 10, "paint")
    # Two rows of tents with an alley between them, open towards the tower.
    kinds = ["juice", "food", "spices", "fruit", "food", "clothes", "fruit", "spices"]
    for i in range(7):
        c = parts["stalls_near" if i < 3 else "stalls_far"]
        tent(c, (-7.2 - 0.25 * (i % 2), 8.2 + i * 5.6, 0), 90, rng, kinds[i])
        tent(c, (7.2 + 0.25 * (i % 2), 9.4 + i * 5.6, 0), -90, rng, kinds[(i + 3) % 8])
    for i, x in enumerate((-15.5, 15.8)):
        c = parts["stalls_far"]
        for k in range(5):
            tent(c, (x, 13 + k * 7.5, 0), 90 if x < 0 else -90, rng, kinds[(i + k + 1) % 8])
    for x, y in ((-3.9, 12.0), (3.6, 15.5), (-3.2, 21.0), (3.9, 25.5), (-10.5, 4.0), (9.8, 3.4)):
        parasol(parts["stalls_near" if y > 5 else "stalls_back"], (x, y, 0), rng)
    # Behind Simo, for the pictures before and after the game.
    c = parts["stalls_back"]
    for x, kind in ((-9.5, "clothes"), (-3.6, "juice"), (2.6, "food"), (8.6, "spices")):
        tent(c, (x, -9.6, 0), 180, rng, kind)
    for y, kind in ((-4.0, "fruit"), (-10, "spices")):
        tent(c, (-13.5, y, 0), 90, rng, kind)
        tent(c, (13.5, y + 1, 0), -90, rng, kind)
    # The red buildings all around.
    for x, y, turn, wide, high in ((-30, 58, 12, 30, 7.6), (6, 66, 0, 34, 6.8), (38, 56, -14, 28, 8.2), (-37, 22, 84, 36, 7.4), (-37, -14, 92, 30, 8.0),
                                   (37, 20, -86, 38, 7.0), (37, -16, -92, 28, 7.8), (-17, -27, 180, 32, 7.8), (17, -26, 180, 32, 7.0)):
        long_house(parts["houses" if y > 0 else "houses_back"], (x, y, 0), turn, wide, high, rng)
    for x, y in ((-3.4, 4.9), (3.7, 5.6), (-4.4, -4.6), (5.0, -4.2), (0.4, 34)):
        lamp_post(parts["stalls_near" if y > 0 else "stalls_back"], (x, y, 0))
    return parts


def distance():
    """What stands behind the roofs: trees, more roofs, and a tower in the last light."""
    c, rng = kit.Chunk(), random.Random(77)
    for x, y, r, high in ((-46, 74, 5, 9), (-38, 80, 6, 10), (-29, 78, 5.5, 9), (-21, 84, 6, 11), (-2, 86, 6, 10), (5, 82, 4.5, 8), (26, 84, 5, 9), (40, 78, 5.5, 10), (50, 70, 5, 9), (-54, 66, 5, 9)):
        tree(c, (x, y, 0), rng, r, high)
    for i in range(26):
        x = -120 + i * 9.6
        f = kit.Frame(c, (x, 105 + rng.uniform(0, 30), 0), X)
        h, w = rng.uniform(6, 11), rng.uniform(8, 13)
        tint = rng.choice(RED_WALL)
        f.box("plaster", 0, w, 0, h, -8, 0, tint)
        for k in range(int(w / 2.2)):
            if rng.random() < 0.55:
                f.rect("window_warm", 0.8 + k * 2.2, 1.6 + k * 2.2, h - 3, h - 1.8, "ffffff", 0.02, 9)
    # The tower, far behind: only a shape against the sky.
    tower = kit.Chunk()
    kit.minaret(tower, Vector((0, 0, 0)))
    size = 1.5
    move = lambda v: Vector((v.x * size * 0.92 - 150, v.y * size * 0.92 + 225, v.z * size))
    for face, uvs, mat, tint in zip(tower.faces, tower.uvs, tower.mats, tower.tints):
        c.poly(mat, [move(tower.verts[i]) for i in face], uvs, "ffffff")
        c.tints[-1] = tint
    return c


# One name after the folder builds that piece only.
ONLY = sys.argv[sys.argv.index("--") + 2:]
for name, part in square().items():
    if not ONLY or name in ONLY:
        kit.export(name, part, OUT)
if not ONLY or "distance" in ONLY:
    kit.export("distance", distance(), OUT)
