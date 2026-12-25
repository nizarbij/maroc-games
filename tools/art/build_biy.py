"""Builds the place of the seventh round: a derb of the medina with an earthen ground.

blender -b --factory-startup -P build_biy.py -- <project folder>

x across, y away from Simo, z up. The marbles are played around the origin. The ground has an
opening there: "pit" (a hole with its slope) or "level" fills it. "ring" and "line" are what the
boys scratched into the earth. The houses are made with the pieces of the medina.
"""
import math
import pathlib
import random
import sys

from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_massa as M
import souk
from build_massa import C, Frame, Chunk, Rect, X, Y, Z, cable, cylinder, kit

OUT = M.ROOT / "maps/biy/models"
rng = random.Random(21)
M.rng = rng
kit.TILE["earth"] = 1.9
LEFT, RIGHT, BACK, FRONT = -2.75, 2.6, 13.0, -6.0
WHITE, OCHRE, SAND, CREAM = "efe6d6", "d9a86c", "dcc49c", "e8d8b8"
HOLE, SLOPE, DEEP, OPEN = 0.055, 0.125, 0.045, 0.24


def earth(c, x0, x1, y0, y1, cell, high=lambda x, y: 0.0, tint="ffffff"):
    nx, ny = max(1, round((x1 - x0) / cell)), max(1, round((y1 - y0) / cell))
    at = lambda i, j: (x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)
    for i in range(nx):
        for j in range(ny):
            q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
            c.poly("earth", [Vector((x, y, high(x, y))) for x, y in q], [(x / 1.9, y / 1.9) for x, y in q], tint)


def ground(c):
    for x0, x1, y0, y1 in ((LEFT, -OPEN, FRONT, BACK), (OPEN, RIGHT, FRONT, BACK), (-OPEN, OPEN, FRONT, -OPEN), (-OPEN, OPEN, OPEN, BACK)):
        earth(c, x0, x1, y0, y1, 0.6)
    # Pebbles along the walls, where nobody walks.
    for _ in range(150):
        side = rng.choice((LEFT + 0.05, RIGHT - 0.05))
        p = Vector((side + math.copysign(abs(rng.gauss(0, 0.28)), -side), rng.uniform(-5, 9), 0))
        if p.xy.length > 1.7:
            r = rng.uniform(0.008, 0.028)
            cylinder(c, p, r, r * 0.55, r * 0.7, rng.choice(("a58a6c", "8b7458", "c0a688", "7d6a55")), 6, "paint")


def door(f, u, wide, high, tint):
    """An old door of planks with its frame, two steps lower than the paint around it."""
    M.doorway(f, u, wide, high, tint)
    for a, b, z0, z1 in ((u - wide / 2 - 0.12, u - wide / 2, 0, high + 0.12), (u + wide / 2, u + wide / 2 + 0.12, 0, high + 0.12), (u - wide / 2, u + wide / 2, high, high + 0.12)):
        f.box("plaster", a, b, z0, z1, 0, 0.045, "f3ead8", 9, True)
    f.box("cement", u - wide / 2 - 0.18, u + wide / 2 + 0.18, 0, 0.11, 0, 0.30, "b8a88e", 0.8, True)


def houses(c, x, u_dir, start, plan):
    """One side of the lane. Each house: width, height, colour, the paint below, and its doors and windows."""
    at = 0.0
    for wide, high, tint, below, holes in plan:
        f = Frame(c, Vector((x, start, 0)) + u_dir * at, u_dir)
        openings = [Rect(u, w / 2, z0, z1) for _, u, w, z0, z1, _ in holes]
        f.wall("plaster", 0, wide, 0, high, tint, openings, 0.0, 0.6)
        if below:
            M.dado(f, wide, [o for o in openings if o.z0 < 1.1], rng.uniform(0.95, 1.25), below)
        for kind, u, w, z0, z1, paint in holes:
            if kind == "door":
                door(f, u, w, z1, paint)
            else:
                C.pane(f, u, w, z0, z1, 0.14)
                M.cage(f, u, w + 0.10, z0 - 0.05, z1 + 0.05, 0.10, "3a2f28")
                f.box("plaster", u - w / 2 - 0.1, u + w / 2 + 0.1, z0 - 0.09, z0, 0, 0.09, "f3ead8", 9, True)
        # The rough top of the wall, and a pipe between two houses.
        f.box("plaster", 0, wide, high, high + 0.14, -0.35, 0.05, tint, 1.5, True)
        f.box("metal", wide - 0.06, wide, 0.3, high, 0.0, 0.06, "7d6f60", 9, True)
        # Plaster that has fallen off: the bricks are seen.
        for _ in range(2):
            u, z, r = rng.uniform(0.6, wide - 0.6), rng.uniform(1.3, high - 0.8), rng.uniform(0.14, 0.34)
            if all(abs(o.cx - u) > o.hw + r + 0.1 for o in openings):
                ring = [f.at(u + math.cos(a) * r * k, z + math.sin(a) * r * k * 0.7, 0.006) for a, k in ((i * math.tau / 11, rng.uniform(0.7, 1.15)) for i in range(11))]
                c.poly("brick", ring, [((p - f.o).dot(f.u) * 0.9, p.z * 0.9) for p in ring], "c99a78")
        at += wide


def bicycle(c, at, turn, tint, lean):
    """An old bicycle that leans against the wall."""
    ahead = Vector((math.cos(turn), math.sin(turn), 0))
    side = Z.cross(ahead)
    up = (Z * math.cos(lean) + side * math.sin(lean)).normalized()
    p = lambda a, h, s=0.0: Vector(at) + ahead * a + up * h + side * s
    for a in (0.0, 1.02):
        for r, thick, colour in ((0.33, 0.017, "1d1b1a"), (0.305, 0.009, "b9b6ae")):
            for i in range(22):
                t0, t1 = i * math.tau / 22, (i + 1) * math.tau / 22
                souk.tube(c, p(a + math.cos(t0) * r, 0.345 + math.sin(t0) * r), p(a + math.cos(t1) * r, 0.345 + math.sin(t1) * r), thick, thick, colour, 5)
        for i in range(8):
            t = i * math.tau / 8 + 0.2
            souk.tube(c, p(a, 0.345), p(a + math.cos(t) * 0.30, 0.345 + math.sin(t) * 0.30), 0.0025, 0.0025, "c9c6bf", 3)
    for a, b, r in (((0, .345), (.40, .32), .011), ((0, .345), (.30, .80), .010), ((.40, .32), (.28, .86), .014), ((.40, .32), (.86, .74), .015), ((.30, .78), (.85, .83), .014), ((.83, .92), (1.02, .345), .013)):
        souk.tube(c, p(*a), p(*b), r, r, tint, 7)
    souk.tube(c, p(0.16, 0.885), p(0.40, 0.90), 0.055, 0.025, "3a2417", 7)
    souk.tube(c, p(0.83, 0.92), p(0.80, 1.0), 0.011, 0.011, "b9b6ae", 6)
    souk.tube(c, p(0.80, 1.0, -0.26), p(0.80, 1.0, 0.26), 0.012, 0.012, "b9b6ae", 6)
    for s in (-1, 1):
        souk.tube(c, p(0.80, 1.0, 0.17 * s), p(0.70, 0.99, 0.29 * s), 0.016, 0.016, "2a2320", 6)
        souk.tube(c, p(0.40, 0.32, 0.05 * s), p(0.40 + 0.12 * s, 0.32 - 0.11 * s, 0.07 * s), 0.009, 0.009, "8f8b84", 5)
    # The rack behind the saddle.
    for s in (-0.05, 0.05):
        souk.tube(c, p(-0.22, 0.72, s), p(0.26, 0.74, s), 0.006, 0.006, "8f8b84", 4)


def lane(c):
    door_l, win = "door", "window"
    houses(c, LEFT, Y, FRONT, [
        (4.2, 4.6, SAND, None, [(door_l, 1.4, 1.0, 0, 2.15, "55705a"), (win, 3.2, 0.62, 1.7, 2.6, "")]),
        (4.6, 5.4, WHITE, "a9784e", [(door_l, 3.0, 1.05, 0, 2.2, "2f6b7a"), (win, 1.3, 0.62, 1.5, 2.4, ""), (win, 3.0, 0.7, 3.4, 4.4, "")]),
        (4.4, 4.9, OCHRE, None, [(door_l, 2.7, 1.15, 0, 2.3, "7a4a2c"), (win, 1.1, 0.6, 2.0, 2.9, ""), (win, 3.5, 0.6, 3.4, 4.2, "")]),
        (5.8, 6.0, CREAM, "8fa6a0", [(door_l, 1.6, 1.0, 0, 2.15, "8a5a34"), (win, 4.0, 0.7, 1.7, 2.7, "")]),
    ])
    houses(c, RIGHT, -Y, BACK, [
        (4.4, 5.6, WHITE, None, [(door_l, 2.2, 1.0, 0, 2.15, "4f7a5a"), (win, 3.7, 0.6, 1.9, 2.8, "")]),
        (4.6, 4.8, SAND, "b5835a", [(door_l, 2.9, 1.1, 0, 2.25, "6b3f26"), (win, 1.2, 0.62, 1.7, 2.6, "")]),
        (4.8, 5.6, CREAM, None, [(win, 1.0, 0.62, 1.6, 2.5, ""), (door_l, 2.9, 1.05, 0, 2.2, "3f6f86"), (win, 2.9, 0.7, 3.5, 4.5, "")]),
        (5.2, 4.7, OCHRE, None, [(door_l, 1.8, 1.0, 0, 2.15, "7a4a2c"), (win, 3.8, 0.6, 1.8, 2.7, "")]),
    ])
    # The lane goes under a house, and is closed by another one behind it.
    kit.covered_passage(c, 8.2, 10.4, 2.9, SAND)
    end = Frame(c, (LEFT, BACK, 0), X)
    end.wall("plaster", 0, RIGHT - LEFT, 0, 6.2, WHITE, [Rect(2.6, 0.55, 0, 2.2)], 0.0, 1.2)
    door(end, 2.6, 1.1, 2.2, "2f6b7a")
    back = Frame(c, (RIGHT, FRONT, 0), -X)
    back.wall("plaster", 0, RIGHT - LEFT, 0, 5.2, SAND, [Rect(2.4, 0.55, 0, 2.2)], 0.0, 1.2)
    door(back, 2.4, 1.1, 2.2, "7a4a2c")
    for y, a, b in ((-3.4, 4.0, 4.3), (4.4, 4.2, 4.5)):
        cable(c, Vector((LEFT, y, a)), Vector((RIGHT, y + 0.5, b)), 0.4, "26231f", 0.010, 12)
    C.clothes(Frame(c, (LEFT, 6.6, 0), X), 0.8, 4.6, 4.05, 0.0, rng)
    cable(c, Vector((LEFT, 6.6, 4.1)), Vector((RIGHT, 6.6, 4.1)), 0.06, "e0ddd4", 0.006, 10)


def life(c):
    bicycle(c, (LEFT + 0.36, 2.15, 0), math.pi / 2, "2f5f86", 0.20)
    bicycle(c, (RIGHT - 0.36, 5.4, 0), -math.pi / 2, "8c2f28", 0.20)
    for x, y, s in ((RIGHT - 0.28, 1.05, 0.62), (RIGHT - 0.3, -1.9, 0.7), (LEFT + 0.3, 4.9, 0.7), (LEFT + 0.28, 0.35, 0.5)):
        kit.plant(c, Vector((x, y, 0)), s)
    for x, y, z, name, turn in ((RIGHT - 0.36, 3.1, 0, "plastic_crate_01", 8), (RIGHT - 0.38, 3.08, 0.29, "plastic_crate_02", -7), (LEFT + 0.32, -1.5, 0, "wooden_bucket_01", 30), (LEFT + 0.45, 5.9, 0, "cardboard_box_01", 20)):
        c.thing(name, (x, y, z), turn, 0.95, True)
    # A long stone to sit on, along the wall.
    Frame(c, (LEFT, -0.95, 0), Y).box("cement", 0, 1.1, 0, 0.32, 0, 0.36, "cdbb9d", 0.5, True)


def height(x, y):
    r = math.hypot(x, y)
    if r < HOLE:
        return -DEEP * math.sqrt(max(0.0, 1 - (r / HOLE) ** 2)) ** 0.6 - 0.004
    if r < SLOPE:
        # The slope, and a little rim of the earth that was dug out.
        t = (r - HOLE) / (SLOPE - HOLE)
        return -0.004 * (1 - t) ** 2 + 0.0045 * math.sin(math.pi * t) * (0.6 + 0.4 * math.sin(5 * math.atan2(y, x)))
    return 0.0


def pit(c):
    """Rings around the hole, so that its edge is round; then the square opening."""
    radii = [0.0, 0.018, 0.034, 0.045, 0.051, 0.0545, 0.057, 0.066, 0.080, 0.096, 0.112, 0.128, 0.17]
    n = 40
    p = lambda r, i: (r * math.cos(i * math.tau / n), r * math.sin(i * math.tau / n))
    for r0, r1 in zip(radii, radii[1:]):
        dark = "7a5b40" if r1 <= 0.046 else "b08d6c" if r1 <= 0.058 else "e9d9c6" if r1 <= 0.115 else "ffffff"
        for i in range(n):
            q = [p(r0, i), p(r1, i), p(r1, i + 1), p(r0, i + 1)] if r0 > 0 else [(0, 0), p(r1, i), p(r1, i + 1)]
            c.poly("earth", [Vector((x, y, height(x, y))) for x, y in q], [(x / 1.9 * 1.6, y / 1.9 * 1.6) for x, y in q] if r1 <= 0.058 else [(x / 1.9, y / 1.9) for x, y in q], dark)
    for i in range(n):
        a, b = p(radii[-1], i), p(radii[-1], i + 1)
        edge = lambda q: tuple(v * OPEN / max(abs(q[0]), abs(q[1])) for v in q)
        q = [a, edge(a), edge(b), b]
        c.poly("earth", [Vector((x, y, 0)) for x, y in q], [(x / 1.9, y / 1.9) for x, y in q], "ffffff")


def scratch(c, points, wide):
    """A line drawn with a stick: dark in the middle, with loose earth on both sides."""
    for (a, b) in zip(points, points[1:]):
        side = Z.cross((b - a).normalized())
        for out0, out1, tint in ((-0.5, 0.5, "ffffff"),):
            k0, k1 = (0.75 + 0.25 * math.sin(p.x * 61 + p.y * 47) for p in (a, b))
            c.poly("scratch", [a + side * wide * out1 * k0, a + side * wide * out0 * k0, b + side * wide * out0 * k1, b + side * wide * out1 * k1], [(0, 0)] * 4, tint)


made = Chunk()
for part in (ground, lane, life):
    part(made)
kit.export("lane", made, OUT)

made = Chunk()
pit(made)
kit.export("pit", made, OUT)
made = Chunk()
earth(made, -OPEN, OPEN, -OPEN, OPEN, 0.24)
kit.export("level", made, OUT)
made = Chunk()
wobble = random.Random(3)
ring = [Vector((math.cos(i * math.tau / 90), math.sin(i * math.tau / 90), 0)) * (0.2 + 0.002 * math.sin(i * 0.9) + 0.0015 * math.sin(i * 2.3)) + Z * 0.0025 for i in range(90)]
scratch(made, ring + ring[:1], 0.009)
kit.export("ring", made, OUT)
made = Chunk()
scratch(made, [Vector((-0.42 + i * 0.03, 0.003 * math.sin(i * 0.8), 0.0025)) for i in range(29)], 0.011)
kit.export("line", made, OUT)
