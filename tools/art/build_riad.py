"""Builds the place of the sixth round: the courtyard of a riad, with a table for draughts.

blender -b --factory-startup -P build_riad.py -- <project folder>

x across, y away from Simo, z up. The board is at the origin, Simo sits at -y with the tiled wall
behind him, the other player at +y. After the owner's picture, which was only looked at: tiles and
carved plaster, two horseshoe arches, a wooden balcony, a pergola with a vine, clay pots, tea.
"""
import math
import pathlib
import random
import sys

from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_medina as kit
import souk
from build_medina import Arch, Chunk, Frame, Rect, X, Y, Z, cylinder

OUT = kit.ROOT / "maps/riad/models"
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(12)
kit.TILE.update({"zellige": 1.35, "straw": 1.0, "board": 1.0, "zellige_border": 1.2, "frieze": 1.36})
EAST, WEST, SOUTH, NORTH, HIGH = 4.2, -7.0, -1.75, 4.6, 6.3
OCHRE, PINK = "e2b283", "dda782"
DARK_WOOD, RED_WOOD, PALE_WOOD = "5a3420", "7a4526", "c79a5c"
TABLE = 0.586


def band(f, mat, u0, u1, z0, z1, out):
    """A strip of tiles or plaster that repeats along the wall."""
    size = kit.TILE[mat]
    f.rect(mat, u0, u1, z0, z1, "ffffff", out, 1.2, lambda s, t: ((u0 + (u1 - u0) * s) / size, t))


def tiled(f, u0, u1, openings=(), top=1.62):
    """The lower part of a wall: mosaic, its border, the carved frieze over it."""
    f.wall("zellige", u0, u1, 0.16, top, "ffffff", openings, 0.012, 0.8)
    f.wall("paint", u0, u1, 0.0, 0.16, "20386e", openings, 0.02, 0.8)
    parts, at = [], u0
    for op in sorted(openings, key=lambda o: o.cx):
        wide = max(op.half(top + 0.1), op.half(top + 0.5))
        parts.append((at, op.cx - wide))
        at = op.cx + wide
    for a, b in parts + [(at, u1)]:
        if b - a > 0.05:
            band(f, "zellige_border", a, b, top, top + 0.30, 0.016)
            band(f, "frieze", a, b, top + 0.30, top + 0.64, 0.03)
            f.box("plaster", a, b, top + 0.64, top + 0.68, 0, 0.06, "f1e4ca", 2, True)


def crown(f, w):
    """The upper edge: a wooden cornice and green tiles."""
    f.box("wood", 0, w, HIGH - 0.42, HIGH - 0.30, 0, 0.16, RED_WOOD, 3, True)
    for i in range(int(w / 0.42)):
        f.box("wood", 0.12 + i * 0.42, 0.20 + i * 0.42, HIGH - 0.30, HIGH - 0.16, 0, 0.34, DARK_WOOD, 9, True)
    f.strip("eave", 0, w, HIGH - 0.16, HIGH + 0.18, 0.02, lean=0.5)


def leaf(c, at, way, size, tint):
    side = way.cross(Z)
    side = (side.normalized() if side.length > 0.1 else X) * size * 0.42
    tip, root = at + way * size, at
    middle = at + way * size * 0.45 + Z * size * 0.10
    normal = side.cross(way).normalized()
    normal = normal if normal.z > 0 else -normal
    for face in ([root, middle + side, tip, middle - side], [middle - side, tip, middle + side, root]):
        c.normals[len(c.faces)] = [normal] * 4
        c.poly("paint", face, [(0, 0)] * 4, tint)


GREENS = ["4d7a32", "5f8f3a", "3f6a2c", "78a04a", "557f35"]


def vine(c, points, leaves, spread, size=0.10, flowers=0.0, hang=0.0):
    """A stem through some points with leaves around it, and pink flowers."""
    for a, b in zip(points, points[1:]):
        way = b - a
        n = max(1, int(way.length / 0.4))
        for i in range(n):
            p, q = a + way * i / n, a + way * (i + 1) / n
            side = way.cross(Z if abs(way.normalized().z) < 0.9 else X).normalized() * 0.014
            up = side.cross(way).normalized() * 0.014
            for k in (side, up):
                c.poly("paint", [p - k, q - k, q + k, p + k], [(0, 0)] * 4, "5b4630")
                c.poly("paint", [p + k, q + k, q - k, p - k], [(0, 0)] * 4, "5b4630")
    lengths = [(b - a).length for a, b in zip(points, points[1:])]
    for _ in range(leaves):
        i = rng.choices(range(len(lengths)), lengths)[0]
        at = points[i].lerp(points[i + 1], rng.random()) + Vector([rng.gauss(0, spread) for _ in range(3)])
        at.z -= abs(rng.gauss(0, hang))
        way = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.9, 0.35))).normalized()
        pink = rng.random() < flowers
        leaf(c, at, way, size * rng.uniform(0.7, 1.3) * (0.8 if pink else 1), rng.choice(["c22a72", "d8408a", "b01f62"]) if pink else rng.choice(GREENS))


def pot(c, x, y, size, kind=0):
    """A clay pot with a ring under its rim, and a bush or a small palm."""
    at = Vector((x, y, 0))
    clay = ["b5704a", "a86543", "bd7d55"][kind % 3]
    rows = [(0.70, 0.0), (0.94, 0.16), (1.04, 0.36), (0.98, 0.54), (0.84, 0.66), (0.98, 0.70), (1.02, 0.78), (0.90, 0.78), (0.84, 0.72)]
    r = 0.27 * size
    for (r0, z0), (r1, z1) in zip(rows, rows[1:]):
        cylinder(c, at + Z * z0 * size * 0.72, r * r0, r * r1, (z1 - z0) * size * 0.72, clay, 20, "plaster", cap=False)
    earth = at + Z * 0.50 * size
    cylinder(c, earth, r * 0.86, r * 0.84, 0.01, "4a3524", 14)
    if kind % 2:
        for i in range(15):
            a, up = i * 2.4, 0.5 + 0.5 * ((i * 7) % 15) / 15
            out = Vector((math.cos(a), math.sin(a), 0))
            spine = [earth + (out * (0.70 - 0.42 * up) * t * (0.5 + 0.7 * t) + Z * (1.15 * up * t - 0.40 * t ** 3 * (1.2 - up))) * size for t in (0, 0.3, 0.6, 0.85, 1.0)]
            side = Vector((-math.sin(a), math.cos(a), 0))
            for k, (w0, w1) in enumerate(((0.012, 0.05), (0.05, 0.058), (0.058, 0.032), (0.032, 0.002))):
                p, q = spine[k], spine[k + 1]
                for face in ([p - side * w0, p + side * w0, q + side * w1, q - side * w1], [q - side * w1, q + side * w1, p + side * w0, p - side * w0]):
                    c.normals[len(c.faces)] = [(Z - out * 0.4).normalized()] * 4
                    c.poly("paint", face, [(0, 0)] * 4, GREENS[i % 5])
    else:
        stems = [[earth, earth + Vector((rng.uniform(-.12, .12), rng.uniform(-.12, .12), 0.5)) * size, earth + Vector((rng.uniform(-.3, .3), rng.uniform(-.3, .3), 1.15)) * size] for _ in range(4)]
        for s in stems:
            vine(c, s, 62, 0.13 * size, 0.13 * size)


def stool(c, x, y, turn=0.0, back=False):
    """Round poles and a seat of woven straw; with `back` it is a chair."""
    at, w, high = Vector((x, y, 0)), 0.19, 0.455
    a = math.radians(turn)
    ux, uy = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    legs = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]
    for sx, sy in legs:
        p = at + ux * sx * w + uy * sy * w
        tall = 0.86 if back and sy > 0 else high + 0.015
        cylinder(c, p, 0.021, 0.021, tall, PALE_WOOD, 9, "wood")
    def rod(p, q, r=0.013):
        way = q - p
        side = way.cross(Z).normalized() * r
        ring = [side, Z * r, -side, -Z * r]
        for i in range(4):
            j = (i + 1) % 4
            c.normals[len(c.faces)] = [ring[i].normalized(), ring[i].normalized(), ring[j].normalized(), ring[j].normalized()]
            c.poly("wood", [p + ring[i], q + ring[i], q + ring[j], p + ring[j]], [(0, 0), (way.length, 0), (way.length, 0.1), (0, 0.1)], PALE_WOOD)
            c.normals[len(c.faces)] = [ring[i].normalized(), ring[j].normalized(), ring[j].normalized(), ring[i].normalized()]
            c.poly("wood", [p + ring[i], p + ring[j], q + ring[j], q + ring[i]], [(0, 0), (0, 0.1), (way.length, 0.1), (way.length, 0)], PALE_WOOD)
    for z in (0.14, 0.27):
        for s in (-1, 1):
            rod(at + ux * -w + uy * s * w + Z * z, at + ux * w + uy * s * w + Z * z)
            rod(at + uy * -w + ux * s * w + Z * (z + 0.03), at + uy * w + ux * s * w + Z * (z + 0.03))
    if back:
        for z in (0.60, 0.72, 0.84):
            rod(at - ux * w + uy * w + Z * z, at + ux * w + uy * w + Z * z, 0.018)
    # The seat bulges a little.
    n, e = 6, w + 0.012
    top = lambda i, j: at + ux * (i / n * 2 - 1) * e + uy * (j / n * 2 - 1) * e + Z * (high - 0.012 + 0.030 * (1 - (i / n * 2 - 1) ** 4) * (1 - (j / n * 2 - 1) ** 4))
    for i in range(n):
        for j in range(n):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            c.normals[len(c.faces)] = [Z] * 4
            c.poly("straw", [top(*k) for k in q], [(k[0] / n, k[1] / n) for k in q], "ffffff")
    for way, across in ((ux, uy), (uy, -ux), (-ux, -uy), (-uy, ux)):
        p = at + way * e - across * e + Z * (high - 0.045)
        c.patch("straw", p, across * 2 * e, Z * 0.036, "e8d8b8", 9, lambda s, t: (s, 0.02 + 0.05 * t))


def table(c):
    """Eight sides of dark wood: a small arch and a row of turned bars on each, and the board."""
    r, n = 0.355, 8
    corner = [Vector((math.cos(math.pi / 8 + i * math.pi / 4) * r, math.sin(math.pi / 8 + i * math.pi / 4) * r, 0)) for i in range(n)]
    for i in range(n):
        a, b = corner[i], corner[(i + 1) % n]
        w = (b - a).length
        f = Frame(c, a, (b - a).normalized())
        arch = Arch(w / 2, 0.090, 0.17, 0.104, 0.10)
        f.wall("wood", 0, w, 0.13, 0.385, RED_WOOD, [arch], 0.0, 1)
        Frame(c, b, (a - b).normalized()).wall("wood", 0, w, 0.13, 0.385, "3a2114", [arch], 0.0, 1)
        f.ring(arch, 0.0, 0.016, 0.006, "wood", "9a6238")
        for u in (0.030, w - 0.030):
            f.box("wood", u - 0.030, u + 0.030, 0.0, 0.40, -0.05, 0.008, RED_WOOD, 9)
            f.box("wood", u - 0.014, u + 0.014, 0.42, 0.52, -0.02, 0.006, RED_WOOD, 9)
        f.box("wood", 0, w, 0.385, 0.425, -0.02, 0.014, "8a5130", 9, True)
        f.box("wood", 0, w, 0.51, 0.55, -0.02, 0.014, "8a5130", 9, True)
        for k in range(7):
            p = f.at(0.055 + k * (w - 0.11) / 6, 0.425, -0.004)
            for (r0, z0), (r1, z1) in zip(((0.004, 0), (0.009, 0.02), (0.004, 0.036), (0.010, 0.046), (0.004, 0.056), (0.009, 0.07)), ((0.009, 0.02), (0.004, 0.036), (0.010, 0.046), (0.004, 0.056), (0.009, 0.07), (0.004, 0.086))):
                cylinder(c, p + Z * z0, r0, r1, z1 - z0, "9a6238", 8, "wood", cap=False)
        inner = Frame(c, a * 0.93, f.u)
        inner.rect("wood", 0, w * 0.93, 0.40, 0.54, "24140c")
    # The plate, a little wider than the body.
    k = 1.10
    for i in range(n):
        a, b = corner[i] * k, corner[(i + 1) % n] * k
        c.poly("wood", [a + Z * 0.55, b + Z * 0.55, b + Z * TABLE, a + Z * TABLE], [(0, 0), (0.35, 0), (0.35, 0.04), (0, 0.04)], "8a5130")
        c.poly("wood", [b + Z * 0.55, a + Z * 0.55, Z * 0.55], [(0, 0), (0.3, 0), (0.15, 0.3)], "3a2114")
        c.poly("wood", [a + Z * TABLE, b + Z * TABLE, Z * TABLE], [(a.x, a.y), (b.x, b.y), (0, 0)], RED_WOOD)
    half = 0.45 / (1 - 2 * 72 / 1024) / 2
    f = Frame(c, (-half, -half, 0), X)
    f.box("wood", 0, 2 * half, TABLE, TABLE + 0.05, -2 * half, 0, RED_WOOD, 9)
    c.patch("board", Vector((-half, -half, TABLE + 0.0501)), X * 2 * half, Y * 2 * half, "ffffff", 9, lambda s, t: (s, t))


def glass(c, at):
    cylinder(c, at, 0.021, 0.027, 0.060, "b8721e", 12, "paint")
    cylinder(c, at + Z * 0.060, 0.027, 0.029, 0.022, "efe9da", 12, "paint", cap=False)


def tea(c):
    """A brass tray on crossed legs: the pot, four glasses, a heap of mint."""
    at, high = Vector((-1.12, 0.42, 0)), 0.60
    for i in range(3):
        a = i * math.pi / 3 + 0.3
        d = Vector((math.cos(a), math.sin(a), 0)) * 0.24
        for s in (-1, 1):
            p, q = at - d * s, at + d * s + Z * high
            side = (q - p).cross(Z).normalized() * 0.012
            up = side.cross(q - p).normalized() * 0.012
            for k0, k1 in ((side, up), (up, -side), (-side, -up), (-up, side)):
                c.poly("paint", [p + k0, q + k0, q + k1, p + k1], [(0, 0)] * 4, "2c1c12")
                c.poly("paint", [p + k1, q + k1, q + k0, p + k0], [(0, 0)] * 4, "2c1c12")
    base = at + Z * high
    for (r0, z0), (r1, z1) in (((0.33, 0.0), (0.38, 0.012)), ((0.38, 0.012), (0.395, 0.04)), ((0.395, 0.04), (0.385, 0.042)), ((0.385, 0.042), (0.365, 0.016))):
        cylinder(c, base + Z * z0, r0, r1, z1 - z0, "ffffff", 36, "brass", cap=False)
    cylinder(c, base + Z * 0.015, 0.366, 0.366, 0.001, "ffffff", 36, "brass")
    souk.teapot(c, base + Vector((0.06, 0.10, 0.016)))
    for x, y in ((-0.10, 0.20), (0.22, -0.10), (0.12, -0.18), (-0.16, -0.12)):
        glass(c, base + Vector((x, y, 0.016)))
    heap = base + Vector((-0.02, -0.06, 0.02))
    for i in range(90):
        a, d = rng.uniform(0, 6.28), abs(rng.gauss(0, 0.055))
        leaf(c, heap + Vector((math.cos(a) * d, math.sin(a) * d, rng.uniform(0, 0.045))), Vector((math.cos(a), math.sin(a), rng.uniform(-0.1, 0.8))).normalized(), 0.036, rng.choice(["3f8a3c", "4f9d46", "2f7534"]))


def floor(c):
    c.patch("paving", Vector((WEST, SOUTH, 0)), X * (EAST - WEST), Y * (NORTH - SOUTH), "e6d2b8", 0.7)
    x0, x1, y1 = -2.7, 2.1, 1.35
    c.patch("zellige", Vector((x0, SOUTH, 0.006)), X * (x1 - x0), Y * (y1 - SOUTH), "e8e2d6", 0.6)
    for o, a, b in ((Vector((x0 - 0.12, SOUTH, 0.008)), X * 0.12, Y * (y1 - SOUTH + 0.12)), (Vector((x1, SOUTH, 0.008)), X * 0.12, Y * (y1 - SOUTH + 0.12)), (Vector((x0, y1, 0.008)), X * (x1 - x0), Y * 0.12)):
        c.patch("paint", o, a, b, "20386e", 0.6)
    # A rug in the sun, a little crooked, and another one under the pergola.
    for ox, oy, turn, w, h, which in ((-1.9, 2.35, 6, 3.0, 1.55, 1), (-6.1, 0.5, 84, 2.6, 1.3, 0)):
        a = math.radians(turn)
        u, v = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        n, m = 8, 6
        c.cloth(which, [[Vector((ox, oy, 0.016)) + u * w * i / n + v * h * j / m + Z * 0.006 * math.sin(i * 1.7 + j * 0.9) for i in range(n + 1)] for j in range(m, -1, -1)], turned=True)


def south(c):
    """The wall behind Simo: tiles, two arches with a dark gallery behind them, the balcony."""
    w = EAST - WEST
    f = Frame(c, (EAST, SOUTH, 0), -X)
    arches = [Arch(u, 0.74, 1.95, 0.90) for u in (6.75, 9.15)]
    upper = [Rect(2.6, 0.42, 3.85, 5.0), Rect(10.2, 0.38, 3.85, 4.9)]
    f.wall("plaster", 0, w, 0, HIGH, OCHRE, arches + upper, 0.0, 0.8)
    tiled(f, 0, w, arches)
    for a in arches:
        f.reveal(a, 0.55, "plaster", "e9c79c")
        f.ring(a, 0.0, 0.15, 0.035, "plaster", "f0d6ac")
        f.ring(a, 0.15, 0.20, 0.05, "plaster", "c98f5c")
        # Tiles inside the opening.
        for s, across in ((-1, -f.n), (1, f.n)):
            g = Frame(c, f.at(a.cx + s * (0.74 - 0.004), 0, 0 if s < 0 else -0.55), across)
            g.rect("zellige", 0, 0.55, 0.16, 1.62, "ffffff")
            g.rect("zellige_border", 0, 0.55, 1.62, 1.92, "ffffff", 0.0, 9, lambda q, t: (q * 0.46, t))
    # The gallery.
    back = Frame(c, (EAST - 5.2, SOUTH - 2.0, 0), -X)
    back.wall("plaster", 0, 5.8, 0, 3.4, "b98a62", (), 0, 0.8)
    kit.studded_door(back, 1.55, 1.1, 2.3, DARK_WOOD, "caa57c", False)
    back.rect("zellige", 2.3, 5.8, 0, 1.5, "c8c2b8", 0.01)
    c.patch("paving", Vector((WEST, SOUTH - 2.0, 0.002)), X * 6.0, Y * 2.0, "a8927a", 0.8)
    c.patch("plaster", Vector((WEST, SOUTH - 0.0, 3.2)), X * 6.0, -Y * 2.0, "8a6a4e", 2)
    for x, u in ((WEST, Y), (-1.0, -Y)):
        Frame(c, (x, SOUTH - 2.0 if u.y > 0 else SOUTH, 0), u).rect("plaster", 0, 2.0, 0, 3.4, "a87e5a")
    for op in upper:
        f.box("wood", op.cx - op.hw - 0.06, op.cx + op.hw + 0.06, op.z0 - 0.08, op.z0, 0, 0.10, RED_WOOD, 9, True)
        grille(f, op)
    souk.balcony(f, 7.0, 3.35, 2.6, 0.80)
    for u in (4.9,):
        kit.wall_lantern(f, u, 2.95)
    crown(f, w)


def grille(f, op):
    """An iron window: the dark pane, bars and rings."""
    f.rect("paint", op.cx - op.hw, op.cx + op.hw, op.z0, op.z1, "1b1714", -0.12)
    for s in (-1, 1):
        u = op.cx + s * op.hw
        f.c.patch("plaster", f.at(u, op.z0, 0 if s < 0 else -0.12), (-f.n if s < 0 else f.n) * 0.12, Z * (op.z1 - op.z0), "c89a6c", 9)
    n = max(3, round(op.hw * 2 / 0.13))
    for i in range(n + 1):
        u = op.cx - op.hw + 2 * op.hw * i / n
        f.box("paint", u - 0.007, u + 0.007, op.z0, op.z1, -0.03, -0.015, "2a211c")
    m = round((op.z1 - op.z0) / 0.26)
    for j in range(m + 1):
        z = op.z0 + (op.z1 - op.z0) * j / m
        f.box("paint", op.cx - op.hw, op.cx + op.hw, z - 0.007, z + 0.007, -0.032, -0.012, "2a211c")


def panelled(f, cx, half, height, out=-0.10, leaves=2):
    """A door of old wood in panels, one leaf or two."""
    f.rect("wood", cx - half, cx + half, 0, height, RED_WOOD, out)
    w = 2 * half / leaves
    for k in range(leaves):
        a = cx - half + k * w
        for z0, z1 in ((0.12, 0.62), (0.72, 1.35), (1.45, height - 0.14)):
            for b0, b1 in ((a + 0.07, a + w / 2 - 0.03), (a + w / 2 + 0.03, a + w - 0.07)):
                f.box("wood", b0, b1, z0, z1, out, out + 0.022, "8f5632", 9, True)
                f.box("wood", b0 + 0.04, b1 - 0.04, z0 + 0.05, z1 - 0.05, out + 0.022, out + 0.034, "6a3a20", 9, True)
        if k:
            f.box("wood", a - 0.02, a + 0.02, 0, height, out, out + 0.035, DARK_WOOD, 9)
    cylinder(f.c, f.at(cx + (0.10 if leaves > 1 else half - 0.12), 1.05, out + 0.03), 0.025, 0.025, 0.03, "ffffff", 10, "brass")


def north(c):
    """Behind the other player: the big door in its arch, windows, climbing plants, in the sun."""
    w = EAST - WEST
    f = Frame(c, (WEST, NORTH, 0), X)
    door = Arch(5.3, 0.86, 1.95, 1.0)
    side = Rect(9.6, 0.5, 0, 2.15)
    lows = [Rect(2.6, 0.48, 1.35, 2.75), Rect(7.7, 0.44, 1.35, 2.65)]
    ups = [Rect(2.6, 0.42, 3.9, 5.1), Rect(5.3, 0.46, 3.9, 5.2), Rect(8.4, 0.42, 3.9, 5.1)]
    f.wall("plaster", 0, w, 0, HIGH, OCHRE, [door, side] + lows + ups, 0.0, 0.8)
    for op in lows + ups:
        grille(f, op)
        f.box("plaster", op.cx - op.hw - 0.10, op.cx + op.hw + 0.10, op.z0 - 0.09, op.z0, 0, 0.08, "f0d6ac", 9, True)
    f.reveal(door, 0.40, "plaster", "e9c79c")
    f.ring(door, 0.0, 0.17, 0.03, "zellige", "ffffff")
    f.ring(door, 0.17, 0.23, 0.05, "plaster", "f0d6ac")
    for s in (-1, 1):
        a, b = sorted((door.cx + s * 0.86, door.cx + s * 1.45))
        f.rect("zellige", a, b, 0.0, 1.62, "ffffff", 0.014)
        f.rect("zellige_border", a, b, 1.62, 1.92, "ffffff", 0.018, 9, lambda q, t: (q * 0.49, t))
    g = Frame(c, f.at(0, 0, -0.40), X)
    g.wall("zellige", door.cx - 1.05, door.cx + 1.05, 2.0, 3.1, "e8dcc8")
    panelled(g, door.cx, 0.86, 2.15, 0.02)
    g.box("wood", door.cx - 1.0, door.cx + 1.0, 2.15, 2.28, 0, 0.08, DARK_WOOD, 9, True)
    panelled(f, side.cx, 0.5, 2.15, -0.10, 1)
    f.box("wood", side.cx - 0.62, side.cx + 0.62, 2.15, 2.27, -0.10, 0.04, DARK_WOOD, 9, True)
    # A small roof of wood over the door.
    f.box("wood", door.cx - 1.35, door.cx + 1.35, 3.28, 3.36, 0, 0.62, RED_WOOD, 9, True)
    for i in range(8):
        f.box("wood", door.cx - 1.30 + i * 0.355, door.cx - 1.22 + i * 0.355, 3.14, 3.28, 0, 0.50, DARK_WOOD, 9, True)
    f.strip("eave", door.cx - 1.4, door.cx + 1.4, 3.36, 3.66, 0.02, lean=0.66)
    for u in (3.75, 6.85):
        kit.wall_lantern(f, u, 2.75)
    crown(f, w)
    p = lambda u, z, out=0.07: f.at(u, z, out)
    vine(c, [p(8.75, 0.3), p(8.65, 1.6), p(8.9, 2.7), p(8.3, 3.4), p(7.3, 3.7), p(6.6, 4.4)], 420, 0.17, 0.12, 0.10, 0.18)
    vine(c, [p(4.0, 0.3), p(3.8, 1.5), p(3.75, 2.9), p(3.2, 3.6), p(1.2, 3.5)], 330, 0.15, 0.12, 0.0, 0.15)


def west(c):
    """The far end: a door in the shade of the pergola, a bench with cushions, low tables."""
    w = NORTH - SOUTH
    f = Frame(c, (WEST, SOUTH, 0), Y)
    door = Rect(3.1, 0.62, 0, 2.3)
    ups = [Rect(1.5, 0.42, 3.9, 5.1), Rect(4.6, 0.42, 3.9, 5.1)]
    f.wall("plaster", 0, w, 0, HIGH, PINK, [door] + ups, 0.0, 0.8)
    for op in ups:
        grille(f, op)
    panelled(f, door.cx, 0.62, 2.3, -0.14)
    f.box("wood", door.cx - 0.78, door.cx + 0.78, 2.3, 2.46, -0.14, 0.05, DARK_WOOD, 9, True)
    for u in (2.05, 4.15):
        kit.wall_lantern(f, u, 2.35)
    crown(f, w)
    # The bench along the wall.
    for u0, u1 in ((0.15, 2.2), (4.0, 6.2)):
        f.box("wood", u0, u1, 0.0, 0.26, 0.02, 0.72, RED_WOOD, 9)
        f.box("cloth_plain", u0, u1, 0.26, 0.44, 0.04, 0.74, "a3352a", 0.5)
        f.box("cloth_plain", u0, u1, 0.44, 0.86, 0.03, 0.20, "8f2822", 0.5)
        n = int((u1 - u0) / 0.5)
        for i in range(n):
            a = u0 + 0.05 + i * (u1 - u0) / n
            rows = [[f.at(a + 0.40 * i2 / 3, 0.46 + 0.34 * j2 / 3, 0.30 + 0.07 * math.sin(math.pi * i2 / 3) * math.sin(math.pi * j2 / 3) - 0.09 * j2 / 3) for i2 in range(4)] for j2 in range(3, -1, -1)]
            c.cloth(i % 4, rows)
    # The pergola: posts, two long beams, many small ones, and the vine on top.
    x1, z = WEST + 2.75, 2.85
    for y in (SOUTH + 1.25, SOUTH + 3.4, NORTH - 0.35):
        Frame(c, (x1 - 0.07, y - 0.07, 0), X).box("wood", 0, 0.14, 0, z, -0.14, 0, DARK_WOOD, 9)
        cylinder(c, Vector((x1, y, 0)), 0.15, 0.13, 0.12, "cdb79a", 12, "plaster")
    for x in (WEST + 0.12, x1):
        Frame(c, (x - 0.07, SOUTH, 0), X).box("wood", 0, 0.14, z, z + 0.17, -w, 0, RED_WOOD, 9, True)
    for i in range(int(w / 0.40)):
        Frame(c, (WEST, SOUTH + 0.22 + i * 0.40, 0), X).box("wood", 0, 3.05, z + 0.17, z + 0.27, -0.07, 0, DARK_WOOD, 9, True)
    for i in range(5):
        a = [Vector((WEST + 0.3 + k * 0.72, SOUTH + 0.4 + i * 1.35 + rng.uniform(-0.35, 0.35), z + 0.33 + rng.uniform(-0.04, 0.08))) for k in range(5)]
        vine(c, a, 250, 0.24, 0.14, 0.06, 0.16)
    for i in range(6):
        y = SOUTH + 0.5 + i * 1.02
        vine(c, [Vector((x1 + 0.2, y, z + 0.3)), Vector((x1 + 0.26, y + 0.1, z - 0.15)), Vector((x1 + 0.24, y + 0.05, z - 0.35 - 0.3 * (i % 3)))], 70, 0.08, 0.12, 0.10 if i % 2 else 0.0)


def east(c):
    """Behind the first camera."""
    w = NORTH - SOUTH
    f = Frame(c, (EAST, NORTH, 0), -Y)
    a = Arch(3.1, 0.74, 1.95, 0.90)
    f.wall("plaster", 0, w, 0, HIGH, PINK, [a], 0.0, 0.8)
    tiled(f, 0, w, [a])
    f.reveal(a, 0.4, "plaster", "e9c79c")
    f.ring(a, 0.0, 0.15, 0.035, "plaster", "f0d6ac")
    g = Frame(c, f.at(0, 0, -0.40), -Y)
    g.rect("wood", 2.0, 4.2, 0, 3.2, DARK_WOOD)
    panelled(g, 3.1, 0.74, 2.2, 0.02)
    crown(f, w)


def life(c):
    for x, y, size, kind in ((-2.15, -1.35, 1.05, 1), (-3.55, -1.32, 1.15, 0), (-3.0, 4.15, 1.10, 0), (-0.35, 4.12, 1.20, 1), (0.25, 4.2, 0.80, 0), (1.55, 4.1, 1.15, 0), (-5.6, 4.1, 1.0, 1), (3.7, -1.3, 1.15, 1), (3.75, 4.1, 1.1, 0), (-4.15, 3.9, 0.85, 1)):
        pot(c, x, y, size, kind)
    vine(c, [Vector((-2.15, -1.62, 0.8)), Vector((-1.95, -1.66, 2.4)), Vector((-1.5, -1.66, 3.3)), Vector((-1.7, -1.5, 4.3)), Vector((-2.6, -1.3, 4.7)), Vector((-3.6, -1.2, 4.6))], 460, 0.18, 0.12, 0.42, 0.22)
    # Low tables and chairs of straw in the shade.
    for x, y, turn in ((-5.3, 0.9, 200), (-5.9, 1.75, 10), (-4.75, 1.7, 100), (-5.35, 3.15, 30)):
        stool(c, x, y, turn, True)
    for x, y in ((-5.35, 1.55), (-6.0, 3.4)):
        cylinder(c, Vector((x, y, 0)), 0.16, 0.05, 0.05, RED_WOOD, 14, "wood")
        cylinder(c, Vector((x, y, 0.05)), 0.035, 0.03, 0.50, RED_WOOD, 10, "wood", cap=False)
        cylinder(c, Vector((x, y, 0.55)), 0.34, 0.34, 0.035, RED_WOOD, 24, "wood")
        for k in range(3):
            glass(c, Vector((x + 0.14 * math.cos(k * 2.1), y + 0.14 * math.sin(k * 2.1), 0.585)))
    kit.lantern(c, Vector((WEST + 1.6, 0.4, 2.95)), 1.0)
    kit.lantern(c, Vector((WEST + 1.6, 2.9, 2.95)), 1.0)


made = Chunk()
for part in (floor, south, north, west, east, life):
    part(made)
kit.export("riad", made, OUT)
made = Chunk()
table(made)
tea(made)
stool(made, 0.0, -0.74)
stool(made, 0.0, 0.74)
stool(made, -1.02, -0.72, 40)
kit.export("table", made, OUT)


def man(c):
    """One draughtsman: a turned disc of 41 mm with a groove. The game gives it its colour."""
    rows = [(0.0190, 0.0), (0.0205, 0.0015), (0.0205, 0.0090), (0.0194, 0.0105), (0.0160, 0.0105), (0.0150, 0.0092), (0.0128, 0.0092), (0.0118, 0.0105), (0.0070, 0.0105), (0.0055, 0.0095), (0.0002, 0.0095)]
    rows = [(r * 0.868, h) for r, h in rows]
    for (r0, z0), (r1, z1) in zip(rows, rows[1:]):
        cylinder(c, Z * z0, r0, r1, z1 - z0, "ffffff", 28, "man", cap=False)


made = Chunk()
man(made)
kit.export("man", made, OUT)
