"""The quarters of Casablanca, after the owner's pictures: Art Deco arcades, tram, fish market,
old medina, homes, café square, business towers, Habous, Corniche and port.

Used by build_casablanca.py. A Frame is a wall: u to the right, z up, out towards the road.
"""
import json
import math
import pathlib
import random

from mathutils import Vector

import build_medina as kit
import souk
from build_medina import Arch, Chunk, Frame, Rect, X, Y, Z, IRON, cable, cylinder

CELLS = json.loads((pathlib.Path(__file__).parent / "wares_casa.json").read_text(encoding="utf-8"))
C = None        # build_casablanca, set by it: road, pavement, shops and basic pieces live there
STONE, SAND_WALL = "e9e0cc", ["dcc9a4", "d3bd95", "e3d4b4", "cdb68f", "d9c7a8"]
BOXES = ["b5432e", "2f6690", "d8892a", "4d7f5c", "8e9499", "c9b27a", "7a2f3a", "24506f"]


# --- Small helpers ---------------------------------------------------------------

def facing(c, side, face, y, w):
    """The wall of a building `w` metres wide that starts at `y`, `face` metres from the middle."""
    return Frame(c, (-face, y, C.KERB), Y) if side < 0 else Frame(c, (face, y + w, C.KERB), -Y)


def picture(f, name, u0, u1, z0, z1, out, tint="ffffff"):
    x, y, w, h, _ = CELLS[name]
    f.rect("wares_casa", u0, u1, z0, z1, tint, out, 9, lambda s, t: (x + w * s, y + h * t))


def pictures(f, names, u0, u1, z0, z1, out, tint="ffffff"):
    u, i = u0, 0
    while u < u1 - 0.05:
        wide = (z1 - z0) * CELLS[names[i % len(names)]][4]
        end = u1 if u + wide * 1.4 > u1 else u + wide
        picture(f, names[i % len(names)], u, end, z0, z1, out, tint)
        u, i = end, i + 1


def tilted(c, a, b, up, name, turned=False):
    """A picture on a sloping tray: corner `a`, edges `b` and `up`."""
    x, y, w, h, _ = CELLS[name]
    uv = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    c.poly("wares_casa", [a, a + b, a + b + up, a + up], uv[1:] + uv[:1] if turned else uv, "ffffff")


def both(c, mat, points, uvs, tint):
    c.poly(mat, points, uvs, tint)
    c.poly(mat, points[::-1], uvs[::-1], tint)


def block(c, mat, x0, x1, y0, y1, z0, z1, tint, step=9, bottom=False):
    """A box that is not part of a wall."""
    x0, x1 = sorted((x0, x1))
    Frame(c, (x0, y0, 0), X).box(mat, 0, x1 - x0, z0, z1, -(y1 - y0), 0, tint, step, bottom)
    Frame(c, (x1, y1, 0), -X).rect(mat, 0, x1 - x0, z0, z1, tint, 0, step)


def caps(c, side, near, far, high, rng, ends=(True, True)):
    """Where a chunk is wider than its neighbours, their bare side walls must be shown."""
    a, b = sorted((side * near, side * far))
    for show, f in ((ends[0], Frame(c, (b, 0.0, 0), -X)), (ends[1], Frame(c, (a, C.LENGTH, 0), X))):
        if not show:
            continue
        w = b - a
        f.wall("plaster", 0, w, 0, high, rng.choice(["e6dcc6", "ddd2ba", "ece4d3"]), (), 0.0, 3.0)
        f.box("plaster", 0, w, high, high + 0.5, -0.3, 0.08, "ffffff", 6, True)
        for k in range(int(high // 3.2) - 1):
            if rng.random() < 0.7:
                u = w * rng.uniform(0.25, 0.75)
                C.flat_glass(f, u - 0.35, u + 0.35, 5 + k * 3.15, 5.9 + k * 3.15, 0.012)
                f.box("plaster", u - 0.45, u + 0.45, 4.9 + k * 3.15, 5 + k * 3.15, 0, 0.1, "ffffff")


def closed_sides(f, w, low, high, depth, tint="e3dccb"):
    for u, out, across in ((0, -depth, f.n * depth), (w, 0, f.n * -depth)):
        f.c.patch("plaster", f.at(u, low, out), across, Z * (high - low), tint, 4)


def balustrade(f, u0, u1, z, out, tint="f7f3e9"):
    """A white balcony with stone balusters."""
    f.box("plaster", u0, u1, z - 0.18, z, 0, out, tint, 9, True)
    for u in (u0 + 0.12, u1 - 0.24):
        f.box("plaster", u, u + 0.12, z - 0.5, z - 0.18, 0, out * 0.6, tint, 9, True)
    f.box("plaster", u0, u1, z + 0.82, z + 0.94, out - 0.16, out, tint, 9, True)
    n = max(4, round((u1 - u0) / 0.2))
    for i in range(n + 1):
        u = u0 + 0.04 + (u1 - u0 - 0.08) * i / n
        wide = 0.07 if i in (0, n) else 0.032
        f.box("plaster", max(u0, u - wide), min(u1, u + wide), z, z + 0.82, out - 0.12, out - 0.05, tint)
    for u, turn in ((u0, 1), (u1, -1)):
        both(f.c, "plaster", [f.at(u, z, 0), f.at(u, z, out), f.at(u, z + 0.94, out), f.at(u, z + 0.94, 0)], [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], tint)


def storeys(f, w, base, floors, tint, rng, bays, door=lambda k, b: False, size=1.2, colour=None, storey=3.2, extra=()):
    """Upper floors with real windows. Returns the height of the roof."""
    high, spots = base + floors * storey, []
    openings = list(extra)
    for k in range(floors):
        for b in range(bays):
            cx = w * (b + 0.5) / bays
            low = base + k * storey + (0.1 if door(k, b) else 0.9)
            spots.append((k, b, cx, low, base + k * storey + 2.5))
            openings.append(Rect(cx, size / 2, low, base + k * storey + 2.5))
    f.wall("plaster", 0, w, base, high, tint, openings, 0.0, 3.2)
    for k, b, cx, low, top in spots:
        C.pane(f, cx, size, low, top)
        if colour:
            C.shutters(f, cx, size, low, top, colour, rng)
    return high, spots


def arcade(f, w, high, tint, rng, signs, bay=3.3, depth=3.2, shops=True):
    """A covered walk behind round arches, with the shops at the back."""
    c, n = f.c, max(2, round(w / bay))
    r = w / n * 0.37
    arches = [Arch(w * (i + 0.5) / n, r, min(2.7, high - r - 0.8), r + 1e-4, 0.0, n=10) for i in range(n)]
    f.wall("plaster", 0, w, 0, high, tint, arches, 0.0, 3.2)
    for a in arches:
        f.reveal(a, 0.55, "plaster", "e9e3d4")
        f.ring(a, 0.0, 0.2, 0.04, "plaster", "ffffff")
        for s in (-1, 1):
            u = a.cx + s * (r + 0.11)
            f.box("plaster", u - 0.16, u + 0.16, a.spring - 0.12, a.spring + 0.06, 0, 0.1, "ffffff", 9, True)
    c.patch("sidewalk", f.at(0, 0.004, -depth), f.n * depth, f.u * w, "f2ede2", 2.4)
    c.patch("plaster", f.at(0, high - 0.25, -depth), f.u * w, f.n * depth, "e9e3d4", 3)
    back = Frame(c, f.at(0, 0, -depth), f.u)
    back.wall("plaster", 0, w, 0, high, "e4d9c2", (), 0.0, 3.2)
    for i, a in enumerate(arches):
        u0, u1 = a.cx - r * 0.95, a.cx + r * 0.95
        if shops and i % 4 != 3:
            C.shop_glass(back, u0, u1, 0.4, 2.7, rng.randrange(8), 0.03)
            back.box("paint", u0, u1, 0, 0.4, 0, 0.06, rng.choice(["6b2a22", "24483d", "27364d", "57524a"]))
            if signs:
                C.sign(back, signs[i % len(signs)], a.cx - 1.05, a.cx + 1.05, 2.78, 3.3, 0.1)
        else:
            back.rect("wood", a.cx - 0.8, a.cx + 0.8, 0, 2.6, "7a4a2c", 0.04)
    return arches


# --- Buildings ----------------------------------------------------------------------

def art_deco(f, w, floors, rng, signs, tint="f4efe3"):
    """Boulevard Mohammed V: arcades below, French windows, stone balconies and a stepped top."""
    c, base = f.c, 5.0
    arcade(f, w, base, tint, rng, signs)
    f.box("plaster", 0, w, base - 0.3, base, 0, 0.42, "ffffff", 6, True)
    bays = max(3, round(w / 2.6))
    big = lambda k, b: (b + k) % 3 == 1 if k in (0, 2) else False
    high, spots = storeys(f, w, base, floors, tint, rng, bays, lambda k, b: big(k, b) or k == 1, 1.15, rng.choice([None, "d9d6cc", "8c9a94"]))
    for k, b, cx, low, top in spots:
        if k == 1:
            continue
        if big(k, b):
            balustrade(f, cx - 1.05, cx + 1.05, low, 0.75)
        else:
            f.box("plaster", cx - 0.72, cx + 0.72, low - 0.12, low, 0, 0.16, "ffffff")
        f.box("plaster", cx - 0.76, cx + 0.76, top + 0.1, top + 0.24, 0, 0.16, "ffffff", 9, True)
    # The second floor shares one long iron balcony, as on the oldest of these buildings.
    z = base + 3.2 + 0.1
    C.slab(f, 0.4, w - 0.4, z, 0.85, "f4efe3")
    C.rail(f, 0.4, w - 0.4, z, 0.85)
    for u in (0.0, w - 0.45):
        f.box("plaster", u, u + 0.45, base, high + 0.9, 0, 0.14, "ffffff", 6)
    f.box("plaster", -0.02, w + 0.02, high, high + 0.3, -0.3, 0.55, "ffffff", 6, True)
    f.box("plaster", 0, w, high + 0.3, high + 1.1, -0.3, 0.05, tint, 6)
    for i, rise in enumerate((2.5, 1.9)):
        half = w * (0.14 + 0.09 * i)
        f.box("plaster", w / 2 - half, w / 2 + half, high + 0.3, high + rise, -0.6, 0.12 - 0.05 * i, tint, 6, True)
    closed_sides(f, w, 5.0, high + 1.1, 9)
    for _ in range(2):
        C.dish(c, f.at(rng.uniform(1, w - 1), high + 0.9, -1.4), rng.uniform(-2.4, -0.7))


def habous(f, w, rng, signs, floors=1):
    """The arcades of Habous: low, white, simple, with a stone band and small windows."""
    base = 5.4
    arcade(f, w, base, "f8f4ea", rng, signs, 4.0, 3.4)
    for z in (base - 0.12, base + floors * 3.2 - 0.2):
        f.box("plaster", 0, w, z, z + 0.2, 0, 0.12, "d9c49a", 6, True)
    high, spots = storeys(f, w, base, floors, "f8f4ea", rng, max(2, round(w / 4.0)), size=0.95)
    for k, b, cx, low, top in spots:
        f.box("plaster", cx - 0.62, cx + 0.62, low - 0.12, low, 0, 0.12, "d9c49a", 9, True)
        f.box("wood", cx - 0.7, cx + 0.7, top + 0.05, top + 0.13, 0, 0.42, "7a4a2c", 9, True)
        f.strip("eave", cx - 0.75, cx + 0.75, top + 0.13, top + 0.45, 0.02, lean=0.45)
    f.box("plaster", -0.02, w + 0.02, high, high + 0.8, -0.3, 0.1, "fbf8ef", 6)
    n = round(w / 1.1)
    for i in range(n):
        u = w * (i + 0.5) / n
        f.box("plaster", u - 0.2, u + 0.2, high + 0.8, high + 1.25, -0.28, 0.08, "fbf8ef")
    closed_sides(f, w, 5.0, high + 0.8, 9, "f1ebdc")


def repair_shop(f, u0, u1, rng, height=2.9):
    """A workshop where everything can be repaired. The caller cuts the hole."""
    c, w, d = f.c, u1 - u0, 1.6
    c.patch("plaster", f.at(u0, 0, 0), -f.n * d, Z * height, "8a7a64")
    c.patch("plaster", f.at(u1, 0, -d), f.n * d, Z * height, "8a7a64")
    c.patch("wood", f.at(u0, height, -d), f.u * w, f.n * d, "4a3526")
    c.patch("sidewalk", f.at(u0, 0.004, -d), f.n * d, f.u * w, "8a857a")
    back = Frame(c, f.at(0, 0, -d), f.u)
    pictures(back, ["tools", "straps"], u0, u1, 0.0, height, 0.0, "d8ccbc")
    for s, u in ((-1, u0), (1, u1)):
        a, b = sorted((u, u + s * 0.12))
        f.box("wood", a, b, 0, height, 0, 0.1, "2f6fa8")
        side = u - 0.95 if s < 0 else u + 0.15
        picture(f, "straps", side, side + 0.8, 0.9, 2.1, 0.03)
    f.box("wood", u0 + 0.1, u0 + w * 0.6, 0.72, 0.8, -1.2, -0.45, "6b4a30", 9, True)
    for u in (u0 + 0.16, u0 + w * 0.6 - 0.1):
        f.box("wood", u, u + 0.07, 0, 0.72, -0.55, -0.48, "6b4a30")
    for i in range(5):
        kit.cylinder(c, f.at(u0 + 0.3 + i * 0.27, 0.8, -0.7 - 0.2 * (i % 2)), 0.06, 0.05, 0.1 + 0.05 * (i % 3), rng.choice(["b5432e", "8e9499", "2f6690", "d8a02a"]), 8, "metal")
    for i in range(4):
        # Old tyres.
        kit.cylinder(c, f.at(u1 - 0.42, 0.18 * i, -0.4), 0.33, 0.33, 0.17, "26262a", 14)
    c.thing("wooden_bucket_01", f.at(u1 - 1.0, 0, -0.25), 30, 1.0)


def home(f, w, floors, rng, tint, shops=()):
    """A flat building of the old quarters: beige, patched, lived in."""
    c, base, storey = f.c, 3.9, 3.0
    n = max(2, round(w / 4.0))
    holes, kinds = [], []
    for i in range(n):
        kind = shops[i] if i < len(shops) else "door"
        cx, hw = w * (i + 0.5) / n, {"door": 0.8, "garage": 1.3}.get(kind, 1.45)
        kinds.append((kind, cx, hw))
        holes.append(Rect(cx, hw, 0, 2.9))
    f.wall("plaster", 0, w, 0, base, tint, holes, 0.0, 2.4)
    marks = sorted([0.0, w] + [v for _, cx, hw in kinds for v in (cx - hw, cx + hw)])
    for a, b in zip(marks[::2], marks[1::2]):
        f.box("plaster", a, b, 0, 1.25, 0, 0.025, rng.choice(["7f95a3", "8a9a9a", "a08c72"]))
    for kind, cx, hw in kinds:
        if kind == "repair":
            repair_shop(f, cx - hw, cx + hw, rng)
        elif kind == "grocery":
            C.grocery(f, cx - hw, cx + hw, rng)
        elif kind in souk.B.TRADES:
            souk.workshop(f, cx - hw, cx + hw, rng, kind, 2.9, True)
        else:
            for a, b, z0, z1 in ((cx - hw, cx + hw, 0, 2.9),):
                f.rect("shutter" if kind == "garage" else "wood", a, b, z0, z1, rng.choice(["6e2523", "5a3a26", "35594a"]) if kind == "door" else "8fa9b5", -0.14)
            for u, across, out in ((cx - hw, -f.n, 0), (cx + hw, f.n, -0.14)):
                c.patch("plaster", f.at(u, 0, out), across * 0.14, Z * 2.9, "bba98a", 9)
            if kind == "door":
                f.box("wood", cx - 0.03, cx + 0.03, 0, 2.2, -0.14, -0.08, "3a261a")
                f.box("wood", cx - hw, cx + hw, 2.2, 2.3, -0.14, -0.06, "3a261a")
    bays = max(2, round(w / 2.7))
    door = lambda k, b: (b + k * 2) % 3 == 0
    high, spots = storeys(f, w, base, floors, tint, rng, bays, door, 1.05, rng.choice(["5b7a86", "6d8a6a", "8a6a4a", None]), storey)
    f.box("plaster", 0, w, base - 0.12, base + 0.05, 0, 0.14, "efe6d2", 6, True)
    for k, b, cx, low, top in spots:
        roll = rng.random()
        if door(k, b) and roll < 0.45:
            # A balcony closed in by the family: one more room.
            a, e = cx - 1.0, cx + 1.0
            f.box("plaster", a, e, low - 0.18, low + 0.85, 0, 0.85, rng.choice(["efe6d2", tint, "d7dcd6"]), 9, True)
            front = Frame(c, f.at(0, 0, 0.85), f.u)
            C.flat_glass(front, a + 0.05, e - 0.05, low + 0.85, low + 2.1, -0.03)
            f.box("plaster", a, e, low + 2.1, low + 2.3, 0, 0.88, "e4d9c2", 9, True)
            for u in (a, cx - 0.03, e - 0.06):
                f.box("paint", u, u + 0.06, low + 0.85, low + 2.1, 0.76, 0.85, "e8e4d8")
            for u, turn in ((a, 1), (e, -1)):
                q = [f.at(u, low + 0.85, 0), f.at(u, low + 0.85, 0.82), f.at(u, low + 2.1, 0.82), f.at(u, low + 2.1, 0)]
                both(c, "paint", q, [(0, 0)] * 4, "aebcc0")
        elif door(k, b):
            C.slab(f, cx - 1.05, cx + 1.05, low, 0.85, "ddd0b4")
            C.rail(f, cx - 1.05, cx + 1.05, low, 0.85, rng.choice([IRON, "3c6650", "6d4a33"]))
            if rng.random() < 0.75:
                C.clothes(f, cx - 1.0, cx + 1.0, low + 1.5, 0.95, rng)
        elif roll < 0.3:
            C.air_unit(f, min(max(cx + 0.95, 0.5), w - 0.5), low + 0.9)
        elif roll < 0.5:
            souk.canvas(f, cx - 0.75, cx + 0.75, top + 0.32, rng.choice(["3f7d5c", "3f7d5c", "c9a25a"]), rng, 0.5)
    f.box("plaster", -0.03, w + 0.03, high, high + 0.8, -0.25, 0.08, "e9dfc8", 6, True)
    closed_sides(f, w, 4.0, high + 0.8, 8, "d8caa9")
    for _ in range(3):
        C.dish(c, f.at(rng.uniform(0.6, w - 0.6), high + 0.6, -0.5), rng.uniform(-2.4, -0.7))
    # Wires stapled along the wall.
    for z in (base + 0.35, base + 0.5):
        cable(c, f.at(0, z, 0.06), f.at(w, z + 0.1, 0.06), 0.12, IRON, 0.014, 6)


def scaffold(f, u0, u1, z0, z1, rng):
    """A building site wrapped in blue sheets."""
    c = f.c
    n, m = 8, 5
    grid = [[f.at(u0 + (u1 - u0) * i / n, z0 + (z1 - z0) * j / m, 1.05 + 0.09 * math.sin(i * 1.7 + j * 2.3)) for i in range(n + 1)] for j in range(m + 1)]
    for j in range(m):
        for i in range(n):
            q = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
            both(c, "cloth_plain", q, [(p.y, p.z) for p in q], ["2f6fb0", "3a7cba"][(i // 2 + j) % 2])
    for i in range(5):
        u = u0 + (u1 - u0) * i / 4
        cylinder(c, f.at(u, 0, 1.0), 0.03, 0.03, z1 + 0.6, "9aa0a4", 6, "metal", cap=False)
    for z in (2.5, z0, (z0 + z1) / 2, z1):
        f.box("wood", u0, u1, z, z + 0.05, 0.1, 1.0, "8a6a48", 9, True)


def glass_tower(c, x, y, rx, ry, high, tint="ffffff", base=0.0, sides=28):
    """A round tower of blue glass, like those of the business quarter."""
    ring = [Vector((math.cos(2 * math.pi * i / sides) * rx, math.sin(2 * math.pi * i / sides) * ry, 0)) for i in range(sides + 1)]
    normal = [Vector((v.x / rx ** 2, v.y / ry ** 2, 0)).normalized() for v in ring]
    at, along = Vector((x, y, 0)), 0.0
    round_length = sum((q - p).length for p, q in zip(ring, ring[1:]))
    repeat = max(1, round(round_length / 14)) / round_length
    for i in range(sides):
        p, q = ring[i], ring[i + 1]
        s0, s1 = along * repeat, (along + (q - p).length) * repeat
        along += (q - p).length
        for j in range(4):
            z0, z1 = base + (high - base) * j / 4, base + (high - base) * (j + 1) / 4
            c.normals[len(c.faces)] = [normal[i], normal[i + 1], normal[i + 1], normal[i]]
            c.poly("glass_tower", [at + p + Z * z0, at + q + Z * z0, at + q + Z * z1, at + p + Z * z1], [(s0, z0 / 25), (s1, z0 / 25), (s1, z1 / 25), (s0, z1 / 25)], tint)
        for z0, z1, k in ((high, high + 1.6, 1.02), (base, base + 0.6, 1.02)):
            c.normals[len(c.faces)] = [normal[i], normal[i + 1], normal[i + 1], normal[i]]
            c.poly("plaster", [at + p * k + Z * z0, at + q * k + Z * z0, at + q * k + Z * z1, at + p * k + Z * z1], [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], "f4f4f0")


def glass_block(c, x, y, w, d, high, tint="ffffff"):
    for o, u, wide in (((x - w / 2, y - d / 2, 0), X, w), ((x + w / 2, y - d / 2, 0), Y, d), ((x - w / 2, y + d / 2, 0), -Y, d)):
        f = Frame(c, o, u)
        n = max(1, round(wide / 14))
        f.rect("glass_tower", 0, wide, 0, high, tint, 0, 14, lambda s, t: (s * n, t * high / 25))
        for e in (0, wide - 0.5):
            f.box("plaster", e, e + 0.5, 0, high + 1.5, -0.2, 0.25, "f4f4f0", 14)
        f.box("plaster", 0, wide, high, high + 1.5, -0.4, 0.25, "f4f4f0", 14)


# --- Things on the pavement ------------------------------------------------------------

def tarp(c, x, y, wide, deep, z, tint, rng):
    """A sheet tied to four poles, sagging in the middle."""
    n = 6
    point = lambda i, j: Vector((x - wide / 2 + wide * i / n, y - deep / 2 + deep * j / n,
                                 z - 0.32 * math.sin(math.pi * i / n) * math.sin(math.pi * j / n) + 0.18 * abs(i / n - 0.5) + 0.05 * math.sin(i * 2.1 + j)))
    for i in range(n):
        for j in range(n):
            q = [point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1)]
            both(c, "cloth_plain", q, [(p.x, p.y) for p in q], tint)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cylinder(c, Vector((x + sx * (wide / 2 - 0.05), y + sy * (deep / 2 - 0.05), C.KERB)), 0.025, 0.025, z - C.KERB + 0.05, "c9ced2", 6, "metal", cap=False)


def fish_stall(c, side, y, rng, tint="2f74b8"):
    """Silver fish on ice under a blue sheet, sloping towards the customer."""
    near, far, deep = side * 9.75, side * 11.05, 2.9
    z = C.KERB
    f = Frame(c, (near, y + deep / 2, z), -Y) if side > 0 else Frame(c, (near, y - deep / 2, z), Y)
    f.box("wood", 0, deep, 0, 0.62, -1.25, -0.06, "2a5f94", 9)
    for i, name in enumerate(("fish", "fish_b", "fish", "fish_c", "shrimps", "fish_b")):
        u0, row = (i % 3) * deep / 3 + 0.03, i // 3
        u1 = u0 + deep / 3 - 0.06
        front, back = -0.62 * row, -0.62 * row - 0.58
        low, up = f.at(u0, 0.7 + 0.16 * row, front), f.at(u0, 0.84 + 0.16 * row, back) - f.at(u0, 0.7 + 0.16 * row, front)
        tilted(c, low, f.u * (u1 - u0), up, name, name == "fish" and row == 1)
        f.box("paint", u0, u1, 0.6 + 0.16 * row, 0.74 + 0.16 * row, front - 0.02, front + 0.03, "3d7fb4", 9)
        for u in (u0 - 0.02, u1):
            both(c, "paint", [f.at(u, 0.6 + 0.16 * row, front), f.at(u, 0.75 + 0.16 * row, back), f.at(u, 0.9 + 0.16 * row, back), f.at(u, 0.75 + 0.16 * row, front)], [(0, 0)] * 4, "3d7fb4")
    for i in range(3):
        c.thing("plastic_crate_01", f.at(0.4 + i * 0.95, 0, 0.12 - 0.02 * i), 90 + rng.uniform(-9, 9), 0.75)
    tarp(c, side * 10.35, y, 3.1, deep + 0.5, 2.75, tint, rng)


def parasol(c, x, y, r=1.75, z=2.35, tint="efe4cb"):
    """The wide cream parasols of the café squares."""
    base, n = Vector((x, y, C.KERB)), 8
    cylinder(c, base, 0.3, 0.28, 0.12, "8a8a86", 10)
    cylinder(c, base, 0.035, 0.03, z + 0.55, "8a6a48", 8, "wood")
    ring = [Vector((math.cos(2 * math.pi * i / n) * r, math.sin(2 * math.pi * i / n) * r, 0)) for i in range(n + 1)]
    top = base + Z * (z + 0.62)
    for i in range(n):
        p, q = base + ring[i] + Z * z, base + ring[i + 1] + Z * z
        tone = tint if i % 2 else "e6d9bc"
        both(c, "cloth_plain", [p, q, top], [(p.x, p.y), (q.x, q.y), (x, y)], tone)
        both(c, "cloth_plain", [p - Z * 0.2, q - Z * 0.2, q, p], [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], tone)


def cafe_table(c, x, y, turn, chairs=(20, 160, 265)):
    base = Vector((x, y, C.KERB))
    cylinder(c, base, 0.2, 0.05, 0.08, "3a3a3c", 10, "metal")
    cylinder(c, base, 0.035, 0.035, 0.72, "3a3a3c", 8, "metal")
    cylinder(c, base + Z * 0.72, 0.38, 0.38, 0.03, "e9e2d2", 14)
    for k in range(3):
        a = k * 2.1 + turn
        cylinder(c, base + Vector((math.cos(a) * 0.2, math.sin(a) * 0.2, 0.75)), 0.025, 0.03, 0.09, ["b8742a", "4a2a18", "7a9a3c"][k], 7)
    for a in chairs:
        k = math.radians(a + turn)
        c.thing("plastic_monobloc_chair_01", base + Vector((math.cos(k) * 0.8, math.sin(k) * 0.8, 0)), a + turn + 90, 0.98)


def hedge(c, x0, x1, y0, y1, rng, high=0.9):
    """Clipped bushes in a stone border."""
    block(c, "plaster", x0, x1, y0, y1, C.KERB, C.KERB + 0.3, "e4ded0")
    count = int((x1 - x0) * (y1 - y0) * 7)
    for _ in range(count):
        at = Vector((rng.uniform(x0 + 0.1, x1 - 0.1), rng.uniform(y0 + 0.1, y1 - 0.1), C.KERB + 0.3 + high * rng.uniform(0.15, 0.7)))
        out = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.2, 1))).normalized()
        u = out.orthogonal().normalized() * 0.42
        v = out.cross(u)
        c.normals[len(c.faces)] = [(out + Z * 0.5).normalized()] * 4
        c.poly("leaves", [at - u - v, at + u - v, at + u + v, at - u + v], [(0, 0), (1, 0), (1, 1), (0, 1)], rng.choice(["b9c89a", "d8e0b8", "9fb585"]))


def bench(c, x, y, side):
    f = Frame(c, (x, y - 0.8, C.KERB), Y) if side < 0 else Frame(c, (x, y + 0.8, C.KERB), -Y)
    f.box("plaster", 0.1, 0.3, 0, 0.42, -0.2, 0.2, "d8d2c4")
    f.box("plaster", 1.3, 1.5, 0, 0.42, -0.2, 0.2, "d8d2c4")
    for i in range(3):
        f.box("wood", 0, 1.6, 0.42, 0.47, -0.22 + i * 0.16, -0.09 + i * 0.16, "8a6a48", 9, True)


def rock(c, at, r, rng, tint):
    """A boulder: an uneven ball with flat faces."""
    sides, rings = 7, 4
    bump = [[rng.uniform(0.7, 1.15) for _ in range(sides)] for _ in range(rings + 1)]
    squash = rng.uniform(0.55, 0.85)
    def point(i, j):
        a, b = 2 * math.pi * (i % sides) / sides, math.pi * j / rings
        k = r * (bump[j][i % sides] if 0 < j < rings else bump[j][0])
        return at + Vector((math.cos(a) * math.sin(b) * k, math.sin(a) * math.sin(b) * k * 1.15, math.cos(b) * k * squash))
    for j in range(rings - 1):
        for i in range(sides):
            q = [point(i, j + 1), point(i + 1, j + 1), point(i + 1, j), point(i, j)]
            c.poly("plaster", q if j else q[:3], [(p.x / 2, p.z / 2 + p.y / 2) for p in (q if j else q[:3])], tint)


def container(c, x, y, z, tint, along=True, length=6.06):
    """A shipping container; the ribs come from the texture of the rolling shutters."""
    w, h = 2.44, 2.59
    a, b = (w, length) if along else (length, w)
    block(c, "shutter", x - a / 2, x + a / 2, y - b / 2, y + b / 2, z, z + h, tint, 9)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = x + sx * (a / 2 - 0.06), y + sy * (b / 2 - 0.06)
            block(c, "metal", px - 0.08, px + 0.08, py - 0.08, py + 0.08, z, z + h + 0.01, tint)


def beam(c, a, b, r, tint):
    """A square steel beam between two points."""
    along = (b - a).normalized()
    u = along.cross(Z).normalized() * r if abs(along.z) < 0.99 else X * r
    v = along.cross(u).normalized() * r
    ring = [u + v, v - u, -u - v, u - v]
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        both(c, "metal", [a + p, a + q, b + q, b + p], [(0, 0)] * 4, tint)


def crane(c, x, y, tint="2c69a8", high=30.0):
    """A quay crane with its boom over the water."""
    legs = [Vector((x + sx * 5.5, y + sy * 6.0, -0.2)) for sx in (-1, 1) for sy in (-1, 1)]
    top = [Vector((p.x, p.y, high)) for p in legs]
    for p, q in zip(legs, top):
        beam(c, p, q, 0.42, tint)
    for a, b in ((0, 1), (2, 3), (0, 2), (1, 3)):
        for z in (7.5, high):
            beam(c, legs[a] + Z * z, legs[b] + Z * z, 0.32, tint)
    for a, b in ((0, 2), (1, 3)):
        beam(c, legs[a] + Z * 7.5, top[b], 0.2, tint)
    for s in (-1, 1):
        beam(c, Vector((x + 12, y + s * 1.8, high + 1.2)), Vector((x - 6, y + s * 1.8, high + 1.2)), 0.45, tint)
        # The boom is raised, as when no ship is being served.
        beam(c, Vector((x - 6, y + s * 1.8, high + 1.2)), Vector((x - 24, y + s * 1.8, high + 17)), 0.4, tint)
        beam(c, Vector((x + 4, y + s * 1.8, high)), Vector((x - 1, y, high + 15)), 0.3, tint)
        beam(c, Vector((x - 1, y, high + 15)), Vector((x - 18, y + s * 1.8, high + 11.7)), 0.12, tint)
        beam(c, Vector((x - 1, y, high + 15)), Vector((x + 12, y + s * 1.8, high + 1.6)), 0.12, tint)
    block(c, "metal", x + 5, x + 11, y - 2.4, y + 2.4, high + 1.6, high + 4.8, "f0efe9", 9, True)


def ship(c, x, y, length=62.0):
    """A cargo ship at the quay: black hull, red below, white bridge."""
    half, sea = 6.5, -3.0
    # Outline seen from above, bow towards +y.
    shape = [(-1, -0.5), (1, -0.5), (1, 0.3), (0.72, 0.42), (0.0, 0.5), (-0.72, 0.42), (-1, 0.3)]
    line = [Vector((x + a * half, y + b * length, 0)) for a, b in shape]
    for z0, z1, tint, g0, g1 in ((sea, sea + 1.6, "9a2f26", 0.9, 0.93), (sea + 1.6, 6.0, "1d2836", 0.93, 1.0), (6.0, 6.9, "e9e7e0", 1.0, 1.02)):
        for p, q in zip(line, line[1:] + line[:1]):
            m = Vector((x, y, 0))
            a, b = m + (p - m) * g0 + Z * z0, m + (q - m) * g0 + Z * z0
            c.poly("metal", [a, b, m + (q - m) * g1 + Z * z1, m + (p - m) * g1 + Z * z1], [(0, 0)] * 4, tint)
    c.poly("metal", [p + Z * 6.0 for p in line], [(0, 0)] * len(line), "7a3a30")
    stern = y - length * 0.5
    for z0, z1, d0, d1, w in ((6.0, 10.0, 2.0, 14.0, 5.8), (10.0, 13.0, 3.0, 12.0, 5.4), (13.0, 16.0, 4.0, 11.0, 5.0), (16.0, 18.6, 5.0, 10.0, 6.2)):
        block(c, "plaster", x - w, x + w, stern + d0, stern + d1, z0, z1, "f4f3ee", 6)
        f = Frame(c, (x + w, stern + d0, 0), Y)
        f.rect("paint", 0.4, d1 - d0 - 0.4, z1 - 1.5, z1 - 0.7, "22303c", 0.03)
        g = Frame(c, (x + w, stern + d1, 0), -X)
        g.rect("paint", 0.4, 2 * w - 0.4, z1 - 1.5, z1 - 0.7, "22303c", 0.03)
    block(c, "metal", x - 1.5, x + 1.5, stern + 2.5, stern + 5.5, 18.6, 23.0, "b5432e", 9)
    rng = random.Random(3)
    for row in range(4):
        for k in range(4):
            for level in range(rng.randrange(1, 4)):
                container(c, x - 3.8 + k * 2.55, stern + 19 + row * 6.6, 6.2 + level * 2.6, rng.choice(BOXES))


def far_mosque(c, x, y):
    """The great mosque on its rock, far out on the coast: a landmark on the horizon, never closer."""
    pale, green = "ead9b8", "3f7a62"
    block(c, "plaster", x - 34, x + 24, y - 24, y + 24, -3.4, 1.2, "c9b48e", 9)
    rng = random.Random(9)
    for i in range(46):
        a = 2 * math.pi * i / 46
        rock(c, Vector((x - 5 + 31 * math.cos(a), y + 26 * math.sin(a), -2.8)), rng.uniform(1.4, 2.6), rng, "6d6152")
    for x0, x1, y0, y1, z0, z1 in ((x - 30, x + 6, y - 14, y + 14, 1.2, 15.0), (x - 27, x + 3, y - 10, y + 10, 15.0, 19.0), (x + 6, x + 20, y - 18, y + 18, 1.2, 6.5)):
        block(c, "plaster", x0, x1, y0, y1, z0, z1, pale, 9)
    for k, (grow, z) in enumerate(((0.6, 19.0), (0.0, 20.0), (-1.6, 21.6))):
        block(c, "trim_plain", x - 27 - grow, x + 3 + grow, y - 10 - grow, y + 10 + grow, z, z + 1.2 + 0.4 * k, green, 9, True)
    walls = [(Frame(c, (x + 20, y - 18, 1.2), Y), 36, 9, 4.6), (Frame(c, (x - 30, y - 14, 1.2), X), 36, 7, 10.5), (Frame(c, (x + 6.0, y - 14, 6.5), Y), 28, 7, 6.0)]
    for f, wide, n, tall in walls:
        for i in range(n):
            cx, r = wide * (i + 0.5) / n, wide / n * 0.3
            a = Arch(cx, r, tall - r - 0.6, r * 1.06, 0.08, n=8)
            path = [(cx - r, 0.0)] + a.path(False) + [(cx + r, 0.0)]
            c.poly("paint", [f.at(u, z, 0.06) for u, z in path][::-1], [(0, 0)] * len(path), "7a6548")
            f.ring(a, 0, 0.45, 0.1, "plaster", "f7ecd2")
    # The minaret.
    mx, my, h, z = x + 11, y + 2, 4.4, 1.2
    for o, u in (((mx - h, my - h, 0), X), ((mx + h, my - h, 0), Y), ((mx - h, my + h, 0), -Y)):
        f = Frame(c, o, u)
        f.wall("plaster", 0, 2 * h, z, 52, pale, (), 0, 6)
        for z0, z1, mat, tint in ((38.0, 48.5, "arabesque", "a9d8c0"), (24.0, 25.0, "arabesque", "a9d8c0")):
            f.rect(mat, 0.9, 2 * h - 0.9, z0, z1, tint, 0.08, 3)
        for low, tall in ((9.0, 13.0), (27.0, 9.0)):
            for i in (0, 1):
                cx = h + (i - 0.5) * 3.3
                a = Arch(cx, 1.05, low + tall - 1.6, 1.16, 0.08, n=8, z0=low)
                path = a.path(True)
                c.poly("plaster", [f.at(p, q, 0.05) for p, q in path][::-1], [(p / 3.5, q / 3.5) for p, q in path][::-1], "d2bd92")
                f.ring(a, 0, 0.3, 0.1, "plaster", "f7ecd2")
        f.box("plaster", -0.3, 2 * h + 0.3, 52, 53.4, -0.5, 0.35, "f7ecd2", 9, True)
        for i in range(7):
            f.box("plaster", i * 1.4, i * 1.4 + 0.75, 53.4, 54.6, -0.5, 0.3, "f7ecd2")
    s = 2.4
    block(c, "plaster", mx - s, mx + s, my - s, my + s, 53.0, 62.0, pale, 9)
    block(c, "arabesque", mx - s - 0.06, mx + s + 0.06, my - s - 0.06, my + s + 0.06, 58.5, 60.8, "a9d8c0", 9)
    cylinder(c, Vector((mx, my, 62.0)), 1.9, 1.7, 1.2, green, 12)
    cylinder(c, Vector((mx, my, 63.2)), 1.7, 0.1, 1.8, green, 12)
    for k, r in enumerate((0.55, 0.42, 0.28)):
        cylinder(c, Vector((mx, my, 65.0 + k * 1.1)), r, r * 0.7, 0.9, "d9a441", 10, "metal")


# --- Tram ------------------------------------------------------------------------------------

def tram():
    """A silver tram of four cars, 32 m long, without any operator's name. Its nose is at +y."""
    c = Chunk()
    # Cross-section: half width and height, from the skirt to the roof.
    skin = [(1.12, 0.3), (1.27, 0.9), (1.27, 1.25), (1.2, 2.7), (1.02, 3.15), (0.6, 3.32)]
    noses = [(0.0, 0.72, 0.62), (0.5, 0.88, 0.8), (1.3, 0.97, 0.95), (2.3, 1.0, 1.0)]
    total = 32.0
    stations = [(d - total / 2, w, h) for d, w, h in noses] + [(total / 2 - d, w, h) for d, w, h in noses[::-1]]
    def point(s, k, i):
        y, w, h = stations[s]
        half, z = skin[i]
        return Vector((k * half * w, y, 0.3 + (z - 0.3) * (h if i > 1 else 1.0)))
    mats = [("metal", "8d867c"), ("metal", "c9c0b2"), ("car_glass", "ffffff"), ("metal", "c9c0b2"), ("metal", "b8b0a4")]
    for s in range(len(stations) - 1):
        steps = 1 if s != 3 else 16
        for i, (mat, tint) in enumerate(mats):
            for k in (-1, 1):
                a, b, d, e = point(s, k, i), point(s + 1, k, i), point(s + 1, k, i + 1), point(s, k, i + 1)
                for j in range(steps):
                    q = [a.lerp(b, j / steps), a.lerp(b, (j + 1) / steps), e.lerp(d, (j + 1) / steps), e.lerp(d, j / steps)]
                    n = (q[1] - q[0]).cross(q[3] - q[0]).normalized() * k
                    c.normals[len(c.faces)] = [n] * 4
                    c.poly(mat, q if k > 0 else q[::-1], [(0, 0)] * 4, tint)
        q = [point(s, -1, 5), point(s, 1, 5), point(s + 1, 1, 5), point(s + 1, -1, 5)]
        c.poly("metal", q, [(0, 0)] * 4, "a8a196")
    for end, way in ((0, -1), (len(stations) - 1, 1)):
        for i, (mat, tint) in enumerate(mats):
            q = [point(end, -1, i), point(end, 1, i), point(end, 1, i + 1), point(end, -1, i + 1)]
            c.poly(mat, q if way < 0 else q[::-1], [(0, 0)] * 4, tint)
        for x in (-0.6, 0.6):
            y = way * (total / 2 + 0.012)
            q = [Vector((x - 0.16, y, 0.78)), Vector((x + 0.16, y, 0.78)), Vector((x + 0.16, y, 0.98)), Vector((x - 0.16, y, 0.98))]
            c.poly("lamp", q if way < 0 else q[::-1], [(0, 0)] * 4, "fff4d8")
    for k in (-1, 1):
        f = Frame(c, (k * 1.272, -k * -13.4 if k < 0 else -13.4, 0), Y * k)
        f.rect("paint", 0, 26.8, 1.08, 1.16, "a8261f", 0.01, 9)
        for i in range(20):
            u = i * 1.41
            if u > 26.7:
                break
            wide = 0.1 if i % 4 else 0.34
            c.poly("metal", [f.at(u, 1.25, 0.01), f.at(u + wide, 1.25, 0.01), f.at(u + wide, 2.7, -0.055), f.at(u, 2.7, -0.055)], [(0, 0)] * 4, "c9c0b2" if i % 4 else "3a3a3c")
        for i in range(4):
            # Doors.
            u = 2.0 + i * 6.6
            for e in (u, u + 0.7, u + 1.4):
                f.box("metal", e - 0.025, e + 0.025, 0.35, 2.75, -0.06, 0.02, "2b2b2e")
    for y in (-8.0, 0.0, 8.0):
        block(c, "paint", -1.3, 1.3, y - 0.22, y + 0.22, 0.32, 3.36, "2b2b2e", 9)
    for y in (-13, -10.5, -5.2, -2.8, 2.8, 5.2, 10.5, 13):
        block(c, "paint", -1.05, 1.05, y - 0.9, y + 0.9, 0.05, 0.36, "242426", 9)
    beam(c, Vector((0, 1.0, 3.35)), Vector((0, 2.2, 4.3)), 0.04, "3a3a3c")
    beam(c, Vector((0, 2.2, 4.3)), Vector((0, 1.4, 5.5)), 0.03, "3a3a3c")
    block(c, "metal", -0.8, 0.8, 1.35, 1.45, 5.5, 5.55, "3a3a3c")
    for y in (-6, 5.5):
        block(c, "metal", -0.75, 0.75, y - 1.4, y + 1.4, 3.3, 3.6, "9a948a", 9)
    return c


def rails(c, x, y0=0.0, y1=60.0):
    C.flat(c, x - 1.5, x + 1.5, y0, y1, "b5b1a6", "plaster", 0.02)
    for r in (-0.72, 0.72):
        C.flat(c, x + r - 0.035, x + r + 0.035, y0, y1, "a9abad", "metal", 0.034)
        C.flat(c, x + r + 0.035, x + r + 0.09, y0, y1, "1c1c1c", "paint", 0.03)


# --- The quarters -------------------------------------------------------------------------------

def start(seed, left=True, right=True):
    c = Chunk()
    C.road(c)
    C.lanes(c)
    if left:
        C.sidewalk(c, -1, 0, C.LENGTH)
    if right:
        C.sidewalk(c, 1, 0, C.LENGTH)
    return c, random.Random(seed)


def lamps(c, side, ys=(6, 36), x=None):
    for y in ys:
        C.lamp(c, side * (C.ROAD + 0.55), y)


def rank(c, side, face, plan, build):
    y = 0.0
    for w, *more in plan:
        build(facing(c, side, face, y, w), w, *more)
        y += w


def quarter_art_deco():
    c, rng = start(61)
    rank(c, -1, C.FACE, [(22, 4), (17, 3), (21, 4)], lambda f, w, n: art_deco(f, w, n, rng, [5, 2, 13, 14, 8, 15, 4], rng.choice(["f4efe3", "efe6d2", "f6f2e8"])))
    rank(c, 1, C.FACE, [(18, 3), (24, 4), (18, 4)], lambda f, w, n: art_deco(f, w, n, rng, [3, 6, 9, 10, 7, 13, 2], rng.choice(["f4efe3", "efe6d2", "f6f2e8"])))
    lamps(c, 1)
    lamps(c, -1, (21, 51))
    return c


def quarter_tram():
    """Avenue with the tram beside the road, behind a row of palms."""
    c, rng = start(62, left=False)
    face = 20.6
    # Platform, tracks, far pavement.
    k = C.KERB
    n = 40
    for i in range(n):
        y, d = C.LENGTH * i / n, C.LENGTH / n
        tint = C.RED if i % 2 else C.KERB_WHITE
        c.patch("plaster", Vector((-C.ROAD, y, 0)), Y * d, Z * k, tint, 9)
        c.patch("plaster", Vector((-C.ROAD - 0.22, y, k + 0.004)), X * 0.22, Y * d, tint, 9)
    c.patch("sidewalk", Vector((-10.5, 0, k)), X * 3.5, Y * 60, "ffffff", 2.4)
    c.patch("plaster", Vector((-10.5, 60, 0)), -Y * 60, Z * k, "d9d5ca", 6)
    C.flat(c, -10.5, -10.2, 0, 60, "e8c832", "paint", k + 0.006)
    c.patch("asphalt", Vector((-17.4, 0, 0.0)), X * 6.9, Y * 60, "d8d4c8", 4)
    c.patch("sidewalk", Vector((-face - 0.6, 0, k)), X * (face + 0.6 - 17.4), Y * 60, "ffffff", 2.4)
    c.patch("plaster", Vector((-17.4, 0, 0)), Y * 60, Z * k, "d9d5ca", 6)
    for x in (-12.2, -15.6):
        rails(c, x)
        cable(c, Vector((x, 0, 5.75)), Vector((x, 60, 5.75)), 0.2, IRON, 0.014, 14)
    for y in (4, 24, 44):
        base = Vector((-13.9, y, 0))
        cylinder(c, base, 0.11, 0.08, 6.6, "4d5a55", 8, "metal")
        beam(c, base + Vector((-2.0, 0, 6.0)), base + Vector((2.0, 0, 6.0)), 0.04, "4d5a55")
    # The stop: a glass roof on steel posts, benches, a map.
    block(c, "metal", -10.1, -8.9, 20, 31, 2.75, 2.87, "e4e6e4", 9, True)
    for y in (20.4, 24, 27.2, 30.6):
        block(c, "metal", -9.95, -9.85, y - 0.05, y + 0.05, k, 2.75, "6d7276")
    f = Frame(c, (-9.98, 20.4, k), Y)
    f.box("car_glass", 0.2, 3.4, 0.35, 2.2, -0.02, 0.0, "ffffff")
    f.box("car_glass", 7.0, 10.0, 0.35, 2.2, -0.02, 0.0, "ffffff")
    f.box("metal", 4.4, 6.2, 0.5, 2.1, -0.05, 0.06, "3a4a5a")
    f.rect("billboards", 4.45, 6.15, 0.55, 2.05, "ffffff", 0.07, 9, lambda s, t: (0.01 + 0.48 * s, 0.51 + 0.48 * t))
    for y in (22, 29):
        bench(c, -9.5, y, -1)
    signs = [4, 9, 2, 6, 13, 5, 3, 10, 14, 8, 12, 7, 11, 15, 2, 5, 9, 4]
    rank(c, -1, face, [(15, 5, "deco"), (14, 7, "modern"), (16, 4, "balcony"), (15, 6, "deco")], lambda f, w, n, style: C.building(c, f, w, n, style, rng.choice(C.WHITES), rng, signs))
    caps(c, -1, C.FACE - 0.1, face, 18, rng)
    rank(c, 1, C.FACE, [(16, 5, "deco"), (18, 9, "screen"), (12, 6, "deco"), (14, 4, "balcony")], lambda f, w, n, style: C.building(c, f, w, n, style, rng.choice(C.WHITES), rng, signs))
    lamps(c, 1)
    for y in (12, 50):
        C.ficus(c, 8.7, y, rng)
    return c


def quarter_fish():
    """Around the central market: white arcades, blue sheets, silver fish."""
    c, rng = start(63)
    rank(c, 1, C.FACE, [(20, 1), (20, 1), (20, 1)], lambda f, w, n: habous(f, w, rng, [11, 9, 3], n))
    signs = [11, 9, 3, 11, 8, 6, 11, 10, 2]
    rank(c, -1, C.FACE, [(16, 3, "balcony"), (14, 5, "deco"), (16, 3, "balcony"), (14, 4, "balcony")], lambda f, w, n, style: C.building(c, f, w, n, style, rng.choice(C.WHITES), rng, signs))
    blues = ["2f74b8", "3a84c4", "2a659f"]
    for i, y in enumerate((9.0, 13.2, 17.4, 25.5, 29.7, 38.0, 42.2)):
        fish_stall(c, 1, y, rng, blues[i % 3])
    for i, y in enumerate((23.0, 27.4, 46.5)):
        fish_stall(c, -1, y, rng, blues[(i + 1) % 3])
    lamps(c, 1, (3, 34))
    lamps(c, -1, (18, 53))
    C.ficus(c, -8.7, 8, rng)
    C.ficus(c, 8.7, 54, rng)
    return c


def quarter_old_medina():
    """The old medina: its rampart and gate on one side, clothes shops on the other."""
    c, rng = start(64)
    f = Frame(c, (-C.FACE, 0, C.KERB), Y)
    wall, high, gate = "dcbf92", 7.4, 31.0
    a = Arch(gate, 2.1, 3.1, 2.35, 0.1)
    shops = [(3.0, 6.0, "textile"), (8.2, 11.2, "leather"), (13.4, 16.4, "textile"), (19.0, 22.0, "textile"), (39.0, 42.0, "copper"), (44.2, 47.2, "textile"), (50.0, 53.0, "spices"), (55.2, 58.0, "leather")]
    f.wall("plaster", 0, 60, 0, high, wall, [a] + [Rect((u0 + u1) / 2, (u1 - u0) / 2, 0, 2.7) for u0, u1, _ in shops], 0.0, 2.4)
    for u0, u1, kind in shops:
        souk.workshop(f, u0, u1, rng, kind, 2.7, True)
    for i in range(38):
        u = 0.3 + i * 1.58
        f.box("plaster", u, u + 0.95, high, high + 0.9, -0.6, 0.0, wall)
        f.box("plaster", u - 0.04, u + 0.99, high + 0.9, high + 1.0, -0.64, 0.05, "e9d4aa")
    f.box("plaster", 0, 60, high - 0.9, high - 0.7, 0, 0.08, "e9d4aa", 6, True)
    # The gate, higher than the wall, and a lane of clothes behind it.
    for u0, u1 in ((gate - 4.6, gate - 2.9), (gate + 2.9, gate + 4.6)):
        f.box("plaster", u0, u1, 0, high + 2.6, 0, 0.5, wall, 2.4)
    f.wall("plaster", gate - 2.9, gate + 2.9, high, high + 2.6, wall, (), 0.02)
    f.ring(a, 0.0, 0.5, 0.06, "carved", "f0e2c2")
    f.reveal(a, 1.6, "plaster", "d2b486")
    f.rect("arabesque", gate - 2.7, gate + 2.7, high - 0.6, high + 0.9, "ffffff", 0.1)
    for i in range(6):
        f.box("plaster", gate - 4.5 + i * 1.65, gate - 3.65 + i * 1.65, high + 2.6, high + 3.5, -0.4, 0.4, "e9d4aa")
    lane = 14.0
    c.patch("sidewalk", f.at(gate - 3.4, 0.004, -lane), f.n * lane, f.u * 6.8, "cfc4ae", 2.4)
    for u, way in ((gate - 3.0, -1), (gate + 3.0, 1)):
        g = Frame(c, f.at(u, 0, -1.6 if way < 0 else -lane), -f.n if way < 0 else f.n)
        g.wall("plaster", 0, lane - 1.6, 0, 9, rng.choice(SAND_WALL))
        for k in range(4):
            v = 1.5 + k * 3.0
            souk.garments(g, v, 2.5, rng, 0.8, True)
            g.rect("wood", v + 0.5, v + 1.9, 0, 2.3, "7a4a2c", 0.03)
            souk.canvas(g, v + 0.2, v + 2.3, 3.2, rng.choice(["a8323a", "c9a25a", "2f5d80"]), rng, 0.9)
    end = Frame(c, f.at(0, 0, -lane), f.u)
    end.wall("plaster", gate - 3.4, gate + 3.4, 0, 10, "e3d4b4")
    end.rect("wood", gate - 0.8, gate + 0.8, 0, 2.6, "5a3a26", 0.04)
    kinds = [("textile", "leather", "textile"), ("textile", "repair", "textile"), ("spices", "textile", "grocery"), ("textile", "leather", "door"), ("grocery", "textile", "repair")]
    rank(c, 1, C.FACE, [(12, 2, 0), (12.5, 3, 1), (11.5, 2, 2), (12, 3, 3), (12, 2, 4)], lambda g, w, n, k: home(g, w, n, rng, SAND_WALL[k], kinds[k]))
    lamps(c, 1, (15, 45))
    lamps(c, -1, (25, 56))
    return c


def quarter_homes():
    """A lived-in street: closed balconies, washing, a site wrapped in blue, workshops below."""
    c, rng = start(65)
    left = [(13, 4, 0, ("repair", "door", "grocery")), (11, 3, 1, ("door", "garage", "door")), (12, 4, 2, ("grocery", "repair", "door")), (13, 3, 3, ("door", "garage", "repair")), (11, 4, 4, ("repair", "door", "garage"))]
    right = [(11, 3, 2, ("door", "repair", "door")), (13, 4, 4, ("grocery", "door", "garage")), (12, 4, 0, ("repair", "garage", "door")), (12, 3, 1, ("door", "grocery", "door")), (12, 4, 3, ("garage", "door", "repair"))]
    for side, plan in ((-1, left), (1, right)):
        rank(c, side, C.FACE, plan, lambda f, w, n, k, shops: home(f, w, n, rng, SAND_WALL[k], shops))
    scaffold(facing(c, -1, C.FACE, 24, 12), 0.4, 11.6, 5.2, 15.0, rng)
    for y in (14, 33, 47):
        for k in range(3):
            cable(c, Vector((-11.4, y + k * 0.3, 7.6 + 0.25 * k)), Vector((11.4, y + 2 + k * 0.5, 7.9)), 0.7, IRON, 0.016, 10)
    for side, y in ((1, 9), (-1, 20), (1, 27), (1, 45), (-1, 40), (-1, 55)):
        C.ficus(c, side * 8.7, y, rng, 1.05)
    C.bin_(c, 8.0, 36)
    C.bin_(c, -8.0, 9)
    lamps(c, 1, (18, 52))
    lamps(c, -1, (30,))
    return c


def quarter_cafe():
    """A square full of parasols, in front of old white buildings."""
    c, rng = start(66)
    face = 20.0
    c.patch("sidewalk", Vector((C.FACE + 0.6, 0, C.KERB)), X * (face - C.FACE), Y * 60, "ffffff", 2.4)
    rank(c, 1, face, [(20, 3), (21, 4), (19, 3)], lambda f, w, n: art_deco(f, w, n, rng, [2, 5, 2, 9, 3], "efe4cc"))
    caps(c, 1, C.FACE - 0.1, face, 15, rng)
    for i, y in enumerate((5.5, 10.5, 15.5, 20.5, 33.5, 38.5, 43.5, 48.5)):
        for j, x in enumerate((12.0, 16.2)):
            parasol(c, x + 0.3 * (i % 2), y + 1.2 * j)
            cafe_table(c, x + 0.3 * (i % 2) + 0.75, y + 1.2 * j + 0.3, i * 40 + j * 90)
            if j == 0 or i % 2:
                cafe_table(c, x + 0.3 * (i % 2) - 0.8, y + 1.2 * j - 0.9, i * 70, (90, 270))
    for y in (27, 55):
        C.ficus(c, 14.5, y, rng, 1.5)
    for y0, y1 in ((23.6, 26.0), (28.0, 30.4)):
        hedge(c, 10.6, 11.6, y0, y1, rng)
    signs = [2, 5, 14, 3, 13, 9, 10, 6, 7, 2, 8, 4]
    rank(c, -1, C.FACE, [(17, 5, "deco"), (13, 4, "balcony"), (15, 6, "deco"), (15, 5, "balcony")], lambda f, w, n, style: C.building(c, f, w, n, style, rng.choice(C.WHITES), rng, signs))
    lamps(c, 1, (2, 31))
    lamps(c, -1, (18, 48))
    for y in (8, 28, 40):
        C.ficus(c, -8.7, y, rng)
    return c


def quarter_towers():
    """The business quarter: round glass towers behind lawns and palms."""
    c, rng = start(67)
    for side in (-1, 1):
        a, b = sorted((side * (C.FACE + 0.6), side * 46))
        c.patch("sidewalk", Vector((a, 0, C.KERB)), X * (b - a), Y * 60, "f4f2ec", 4)
        caps(c, side, C.FACE - 0.1, 27, 17, rng)
        lamps(c, side, (6, 36) if side > 0 else (21, 51))
        for y0, y1 in ((3, 13), (17, 28), (33, 44), (48, 57)):
            x0, x1 = sorted((side * 10.8, side * 12.2))
            hedge(c, x0, x1, y0, y1, rng, 0.7)
    glass_tower(c, -25, 14, 9.0, 8.0, 58, "ffffff")
    glass_block(c, -26, 38, 15, 13, 40, "eaf4ff")
    glass_tower(c, -29, 54, 6.5, 6.0, 74, "dfeefc")
    glass_block(c, 26, 12, 14, 14, 46, "e6f2ff")
    glass_tower(c, 27, 36, 10.5, 9.0, 66, "f4faff")
    glass_block(c, 25, 54, 12, 10, 33, "ffffff")
    # Glass halls at the foot of the towers.
    for side, y in ((-1, 14), (-1, 38), (1, 12), (1, 36), (1, 54)):
        x = side * 15.6
        block(c, "plaster", x - 1.7, x + 1.7, y - 4, y + 4, 4.0, 4.4, "ffffff", 9, True)
        for dy in (-3.7, 3.7):
            cylinder(c, Vector((side * 14.3, y + dy, C.KERB)), 0.14, 0.14, 3.9, "e9ebec", 12, "metal", cap=False)
    return c


def quarter_habous():
    c, rng = start(68)
    for side in (-1, 1):
        rank(c, side, C.FACE, [(21, 1), (18, 1), (21, 1)], lambda f, w, n: habous(f, w, rng, [15, 5, 3, 14, 15, 2], n))
        lamps(c, side, (14, 44) if side > 0 else (0.8, 30))
    for side, y in ((-1, 6), (1, 22), (-1, 36), (1, 52)):
        C.ficus(c, side * 8.7, y, rng, 0.9)
    for side, y in ((1, 9), (-1, 21), (1, 38), (-1, 51)):
        bench(c, side * 10.6, y, side)
    return c


def promenade(c, rng, edge=18.6):
    """Wide pavement along the sea, with its low wall."""
    k = C.KERB
    c.patch("sidewalk", Vector((-edge, 0, k)), X * (edge - C.FACE - 0.6), Y * 60, "f6f0e2", 2.4)
    block(c, "plaster", -edge - 0.45, -edge, 0, 60, -3.4, 0.85, "d9c9a6", 3)
    block(c, "plaster", -edge - 0.55, -edge + 0.1, 0, 60, 0.85, 1.0, "f4ecd8", 6, True)
    for y in (7.5, 22.5, 37.5, 52.5):
        bench(c, -edge + 1.0, y, -1)
        base = Vector((-13.2, y + 5, k))
        cylinder(c, base, 0.13, 0.1, 0.9, "2f4a44", 10, "metal")
        cylinder(c, base + Z * 0.9, 0.06, 0.045, 3.4, "2f4a44", 8, "metal")
        for s in (-1, 1):
            cable(c, base + Z * 3.7, base + Vector((0, s * 0.6, 3.95)), 0, "2f4a44", 0.03, 1)
            cylinder(c, base + Vector((0, s * 0.6, 3.95)), 0.1, 0.17, 0.32, "f7f1de", 8)


def homes_by_the_sea(c, rng, plan):
    signs = [9, 2, 13, 5, 9, 14, 2, 3, 9, 6, 13, 2]
    rank(c, 1, C.FACE, plan, lambda f, w, n, style: C.building(c, f, w, n, style, rng.choice(["fbfaf5", "f6f2e8", "f1f0ea"]), rng, signs))


def quarter_beach():
    c, rng = start(69)
    promenade(c, rng)
    caps(c, -1, C.FACE - 0.1, 30, 10.4, rng, (True, False))
    homes_by_the_sea(c, rng, [(16, 7, "modern"), (15, 11, "tower"), (14, 6, "balcony"), (15, 8, "modern")])
    # Sand, down to the water.
    n = 8
    for i in range(n):
        x0, x1 = -19 - 36 * i / n, -19 - 36 * (i + 1) / n
        z0, z1 = -0.7 - 2.7 * (i / n) ** 0.8, -0.7 - 2.7 * ((i + 1) / n) ** 0.8
        c.patch("plaster", Vector((x1, 0, z1)), Vector((x0 - x1, 0, z0 - z1)), Y * 60, "e2c99a" if i < 6 else "b89a6c", 6)
    for i in range(16):
        x, y = rng.uniform(-42, -22), rng.uniform(3, 57)
        base = Vector((x, y, -0.9 - 2.5 * ((-19 - x) / 36) ** 0.8 - C.KERB))
        tone = rng.choice([("d94f3d", "fbf6ea"), ("2f74b8", "fbf6ea"), ("e3b341", "fbf6ea"), ("3f8f6a", "fbf6ea")])
        cylinder(c, base + Z * C.KERB, 0.03, 0.03, 2.1, "e9e4d8", 6)
        for j in range(8):
            p, q = [base + Vector((math.cos(math.pi * a / 4) * 1.25, math.sin(math.pi * a / 4) * 1.25, 1.95)) for a in (j, j + 1)]
            both(c, "cloth_plain", [p, q, base + Z * 2.45], [(p.x, p.y), (q.x, q.y), (x, y)], tone[j % 2])
        block(c, "cloth_plain", x + 0.4, x + 1.1, y - 0.9, y + 0.9, base.z + 0.1, base.z + 0.42, rng.choice(["f0ede6", "8fb0c4", "e3b341"]))
    lamps(c, 1, (4, 34))
    return c


def quarter_rocks():
    c, rng = start(70)
    promenade(c, rng)
    homes_by_the_sea(c, rng, [(17, 6, "deco"), (14, 8, "modern"), (15, 5, "balcony"), (14, 12, "screen")])
    c.patch("plaster", Vector((-29, 0, -4.2)), Vector((10.2, 0, 3.0)), Y * 60, "6d6152", 5)
    for i in range(58):
        x = rng.uniform(-28.5, -19.8)
        rock(c, Vector((x, rng.uniform(0.5, 59.5), -4.1 + (x + 29) * 0.3 + 0.2)), rng.uniform(0.7, 1.5), rng, rng.choice(["5f5548", "746857", "4e463c", "86775f"]))
    far_mosque(c, -104, 58)
    lamps(c, 1, (4, 34))
    return c


def quarter_port():
    """The working port: quay, containers, blue cranes and a cargo ship; warehouses opposite."""
    c, rng = start(71)
    caps(c, -1, C.FACE - 0.1, 24, 13, rng, (False, True))
    k = C.KERB
    c.patch("asphalt", Vector((-25, 0, k - 0.01)), X * (25 - C.FACE - 0.6), Y * 60, "e0dcd2", 4)
    block(c, "plaster", -25.5, -25, 0, 60, -3.4, k + 0.25, "a8a294", 5)
    # The fence of the port, on a low wall.
    f = Frame(c, (-12.3, 0, k), Y)
    f.box("plaster", 0, 60, 0, 0.6, -0.22, 0, "cfc8b8", 6)
    for i in range(31):
        f.box("metal", i * 2 - 0.03, i * 2 + 0.03, 0.6, 2.5, -0.14, -0.08, "6d7276")
    for z in (0.75, 1.6, 2.45):
        f.box("metal", 0, 60, z, z + 0.04, -0.13, -0.09, "6d7276")
    for i in range(150):
        f.rect("metal", i * 0.4, i * 0.4 + 0.018, 0.75, 2.45, "7d8286", -0.1, 9)
    for y, stack in ((5, 3), (11.5, 2), (20, 3), (39, 2), (45.5, 3), (52, 1)):
        for x in (-15.2, -17.9):
            for level in range(max(1, stack - (1 if x < -17 and y % 2 else 0))):
                container(c, x, y, k + level * 2.6, rng.choice(BOXES))
    crane(c, -31.5, 16)
    crane(c, -31.5, 47, "3a7cba", 27.0)
    ship(c, -52, 34)
    for y in range(3, 60, 8):
        cylinder(c, Vector((-24.4, y, k)), 0.22, 0.3, 0.55, "e0a02a", 10, "metal")
    # Warehouses.
    y, i = 0.0, 0
    for w, high, tint in ((21, 8.5, "d9cdb0"), (18, 7.2, "b9c4c6"), (21, 9.0, "dcd3bf")):
        g = facing(c, 1, C.FACE, y, w)
        doors = [Rect(w * (j + 0.5) / 3, 2.1, 0, 4.4) for j in range(3)]
        g.wall("plaster", 0, w, 0, high, tint, doors, 0, 3)
        for j, d in enumerate(doors):
            g.rect("shutter", d.cx - 2.1, d.cx + 2.1, 0.0 if (i + j) % 3 else 2.9, 4.4, ["5f7f95", "8a9a8a", "a86a4a"][(i + j) % 3], -0.2, 9)
            if (i + j) % 3 == 0:
                g.box("wood", d.cx - 1.2, d.cx + 0.9, 0.0, 1.9, -1.9, -0.9, "8a6a48")
                c.patch("plaster", g.at(d.cx - 2.1, 0, -2.2), g.u * 4.2, Z * 4.4, "3a3a38", 9)
            for u, out, way in ((d.cx - 2.1, 0, -g.n), (d.cx + 2.1, -0.2, g.n)):
                c.patch("plaster", g.at(u, 0, out), way * 0.2, Z * 4.4, "bdb29a", 9)
        for j in range(6):
            u = w * (j + 0.5) / 6
            C.flat_glass(g, u - 0.9, u + 0.9, high - 2.1, high - 1.2, 0.02)
        g.box("metal", -0.05, w + 0.05, high, high + 0.4, -0.5, 0.25, "8e9499", 9, True)
        closed_sides(g, w, 3.0, high, 9, "c9bea4")
        C.sign(g, (8, 11, 6)[i], w / 2 - 2.6, w / 2 + 2.6, 5.0, 6.1, 0.12)
        y, i = y + w, i + 1
    lamps(c, 1, (4, 34))
    lamps(c, -1, (19, 49))
    return c


QUARTERS = {"art_deco": quarter_art_deco, "tramway": quarter_tram, "fish_market": quarter_fish, "old_medina": quarter_old_medina, "homes": quarter_homes, "cafe_square": quarter_cafe,
            "towers": quarter_towers, "habous": quarter_habous, "beach": quarter_beach, "rocks": quarter_rocks, "port": quarter_port}
