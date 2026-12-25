"""The shops, houses and courtyards that give each part of the medina its trade.

Used by build_medina.py. Every function draws on a wall "Frame": u to the right, z up,
out towards the street. Pictures of goods come from wares.png (see make_wares.py).
"""
import json
import math
import pathlib

from mathutils import Vector

CELLS = json.loads((pathlib.Path(__file__).parent / "wares.json").read_text(encoding="utf-8"))
Z = Vector((0, 0, 1))
CLOTHES = ["b3202c", "d8892a", "1f4e79", "e9e2d3", "7b1e3a", "2f6f5e", "caa24a", "3a3350", "c85a3a", "8fb0c4", "d9c7a5", "5a2a6b", "a4b04a", "f0ede6"]
SPICES = ["b8230f", "d98a12", "d8b26a", "7d7a34", "5c2418", "e0a321", "a8481a", "8a9440"]
LEATHERS = ["a85a26", "c07a35", "7d3f1c", "5a2a16", "b86a3a", "2f241f"]
B = None        # build_medina, set by it: colours and the basic pieces live there


def wares(f, name, u0, u1, z0, z1, out, tint="ffffff", flip=False, step=9):
    """A picture of goods on a flat piece of wall."""
    x, y, w, h, _ = CELLS[name]
    f.rect("wares", u0, u1, z0, z1, tint, out, step, lambda s, t: (x + w * ((1 - s) if flip else s), y + h * t))


def back_wall(f, u0, u1, z0, z1, out, names, tint):
    """Fills the back of a shop with pictures side by side, every second one mirrored."""
    u, i = u0, 0
    while u < u1 - 0.05:
        name = names[i % len(names)]
        wide = (z1 - z0) * CELLS[name][4]
        end = u1 if u + wide * 1.35 > u1 else u + wide
        wares(f, name, u, end, z0, z1, out, tint, i % 2 == 1)
        u, i = end, i + 1


def disc(f, centre, r, normal, name=None, tint="ffffff", mat="wares", bulge=0.12, sides=14):
    """A plate or tray that faces `normal`."""
    c = f.c
    right = Z.cross(normal)
    right = right.normalized() if right.length > 0.1 else f.u
    up = normal.cross(right)
    if name:
        x, y, w, h, _ = CELLS[name]
        uv = lambda a, k: (x + w * (0.5 + 0.47 * k * math.cos(a)), y + h * (0.5 + 0.47 * k * math.sin(a)))
    else:
        uv = lambda a, k: (0.5 + k * math.cos(a) / 2, 0.5 + k * math.sin(a) / 2)
    point = lambda a, k, d: centre + (right * math.cos(a) + up * math.sin(a)) * r * k + normal * d
    for i in range(sides):
        a, b = 2 * math.pi * i / sides, 2 * math.pi * (i + 1) / sides
        for k0, k1, d0, d1 in ((1.0, 0.72, r * bulge, 0.0), (0.72, 0.0, 0.0, 0.0)):
            if k1 > 0:
                c.poly(mat, [point(a, k0, d0), point(b, k0, d0), point(b, k1, d1), point(a, k1, d1)], [uv(a, k0), uv(b, k0), uv(b, k1), uv(a, k1)], tint)
            else:
                c.poly(mat, [point(a, k0, d0), point(b, k0, d0), centre + normal * d1], [uv(a, k0), uv(b, k0), uv(0, 0)], tint)


def drape(c, a, b, top, drop, tint, rng, folds=3, deep=0.05, rows=3):
    """A piece of cloth hanging between two points, with vertical folds, seen from both sides."""
    n, phase = folds * 3, rng.uniform(0, 6)
    along = b - a
    out = along.normalized().cross(Z)
    grid = []
    for j in range(rows + 1):
        t = 1 - j / rows
        grid.append([a + along * (k / n) + Z * (top - drop * t) + out * deep * (0.35 + 0.65 * t) * math.sin(k * 2.1 + phase) for k in range(n + 1)])
    for j in range(rows):
        for k in range(n):
            q = [grid[j][k], grid[j][k + 1], grid[j + 1][k + 1], grid[j + 1][k]]
            slope = (q[1] - q[0]).cross(Z).normalized()
            for face, normal in ((q, slope), (q[::-1], -slope)):
                c.normals[len(c.faces)] = [normal] * 4
                c.poly("cloth_plain", face, [(p.z * 0.3 + (k + i % 2) * 0.1, p.z) for i, p in enumerate(face)], tint)


def garments(f, u, z, rng, reach=0.58, rug=False):
    """A pole that sticks out of the wall, with djellabas and scarves hung on it."""
    c = f.c
    f.box("wood", u - 0.02, u + 0.02, z, z + 0.035, 0, reach + 0.05, B.WALNUT, bottom=True)
    at = 0.03
    while at < reach - 0.1:
        wide = rng.uniform(0.2, 0.34)
        end = min(reach, at + wide)
        drape(c, f.at(u + rng.uniform(-0.05, 0.05), 0, at), f.at(u + rng.uniform(-0.05, 0.05), 0, end), z, rng.uniform(0.95, 1.5), rng.choice(CLOTHES), rng)
        at = end + 0.015
    if rug:
        drape(c, f.at(u - 0.3, 0, 0.06), f.at(u + 0.3, 0, 0.06), z + 0.4, 1.8, rng.choice(CLOTHES), rng)


def row_of_clothes(f, u0, u1, z, out, rng, drop=(0.55, 0.95)):
    """Scarves and tunics side by side along the front of a shop."""
    u = u0
    f.box("wood", u0, u1, z, z + 0.03, out - 0.015, out + 0.015, B.WALNUT, bottom=True)
    while u < u1 - 0.12:
        w = rng.uniform(0.2, 0.36)
        drape(f.c, f.at(u, 0, out), f.at(min(u + w, u1), 0, out), z, rng.uniform(*drop), rng.choice(CLOTHES), rng, 2, 0.03)
        u += w + rng.uniform(0.0, 0.12)


def bag(f, at, turn, size, rng):
    """A leather satchel on its strap, the front from the picture."""
    c, name = f.c, rng.choice(["bag_a", "bag_b"])
    x, y, w, h, wide = CELLS[name]
    side = (f.u * math.cos(turn) + f.n * math.sin(turn)) * size * wide
    front = side.cross(Z).normalized() * 0.11 * size / 0.3
    low, up = at - Z * (size + 0.26) - side / 2, Z * size
    tint, plain = "ffffff", rng.choice(LEATHERS[:3])
    quad = lambda o, a, b, mat, tone: c.poly(mat, [o, o + a, o + a + b, o + b], [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], tone)
    quad(low + front, side, up, "wares", tint)
    quad(low + side, -side, up, "wares", tint)
    quad(low + side + front, -front, up, "paint", plain)
    quad(low, front, up, "paint", plain)
    for a in (0.12, 0.88):
        p, q, r = low + side * a + up + front / 2, at + side * (a - 0.5) * 0.15, side.normalized() * 0.012
        for face in ([p - r, p + r, q + r, q - r], [p + r, p - r, q - r, q + r]):
            c.poly("paint", face, [(0, 0)] * 4, plain)


def slipper(c, at, ahead, tint, size=0.26):
    """A babouche on a shelf: pointed toe, open heel."""
    side = Z.cross(ahead) * size * 0.19
    toe, top = at + ahead * size * 0.55 + Z * 0.02, at + ahead * size * 0.16 + Z * size * 0.26
    heel = [at - ahead * size * 0.45 - side * 0.8, at - ahead * size * 0.45 + side * 0.8]
    wide = [at + ahead * size * 0.12 - side, at + ahead * size * 0.12 + side]
    for face in ([wide[0], toe, top], [toe, wide[1], top], [heel[0], wide[0], top], [wide[1], heel[1], top]):
        n = (face[1] - face[0]).cross(face[2] - face[0])
        c.poly("paint", face if n.z > 0 else face[::-1], [(0, 0)] * 3, tint)
    c.poly("paint", [heel[0] + Z * 0.03, heel[1] + Z * 0.03, top], [(0, 0)] * 3, "3a2a20")


def slipper_board(f, u0, u1, z0, z1, out0, out1, rng):
    """Rows of babouches on a sloping board, white, yellow and red."""
    c, n = f.c, max(2, int((u1 - u0) / 0.17))
    slope = f.at(0, z1, out0) - f.at(0, z0, out1)
    c.patch("wood", f.at(u0, z0, out1), f.u * (u1 - u0), slope, B.WALNUT, 9)
    ahead = slope.normalized()
    rows = max(2, int(slope.length / 0.27))
    for j in range(rows):
        tint = ["e8c247", "f2eee2", "b3202c", "e07b2a", "3f6f8f", "d9a441"][(j + rng.randrange(3)) % 6]
        for i in range(n):
            slipper(c, f.at(u0 + (u1 - u0) * (i + 0.5) / n, z0, out1) + slope * (j + 0.45) / rows + Z * 0.03, ahead, tint)


def drum(f, u, out, r, height, tint, z=0.0):
    """A painted drum with a cone of spice, as in the pictures of the souk."""
    c, sides = f.c, 14
    x, y, w, h, _ = CELLS["drum"]
    base = f.at(u, z, out)
    ring = [Vector((math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides), 0)) for i in range(sides + 1)]
    for i in range(sides):
        p, q = ring[i], ring[i + 1]
        c.normals[len(c.faces)] = [p, q, q, p]
        k0, k1 = (i % 7) / 7, (i % 7 + 1) / 7
        c.poly("wares", [base + p * r * 0.94, base + q * r * 0.94, base + q * r + Z * height, base + p * r + Z * height],
               [(x + w * k0, y), (x + w * k1, y), (x + w * k1, y + h), (x + w * k0, y + h)], "ffffff")
        up = Z * height
        for r0, z0, r1, z1, tone, mat in ((1.0, 0.0, 1.05, 0.03, "a87b4a", "paint"), (1.05, 0.03, 0.9, 0.035, "a87b4a", "paint")):
            c.poly(mat, [base + up + p * r * r0 + Z * z0, base + up + q * r * r0 + Z * z0, base + up + q * r * r1 + Z * z1, base + up + p * r * r1 + Z * z1], [(0, 0)] * 4, tone)
        steep = r * 1.12
        n0, n1 = (p * 0.7 + Z * 0.7), (q * 0.7 + Z * 0.7)
        c.normals[len(c.faces)] = [n0, n1, (n0 + n1).normalized()]
        c.poly("paint", [base + up + p * r * 0.92 + Z * 0.03, base + up + q * r * 0.92 + Z * 0.03, base + up + Z * steep], [(0, 0)] * 3, tint)


def tray(f, u0, u1, z0, z1, out0, out1, name, rng):
    """A sloping crate of vegetables."""
    c = f.c
    x, y, w, h, _ = CELLS[name]
    f.box("wood", u0, u1, z0 - 0.16, z0, out1 - 0.03, out1, B.CEDAR, bottom=True)
    for u in (u0, u1 - 0.025):
        for flip in (1, -1):
            q = [f.at(u, z0 - 0.16, out1), f.at(u, z1 - 0.16, out0), f.at(u, z1 + 0.03, out0), f.at(u, z0 + 0.03, out1)]
            c.poly("wood", q[::flip], [(0, 0), (0.4, 0), (0.4, 0.1), (0, 0.1)], B.CEDAR)
    nu, nv = 5, 3
    point = lambda i, j: f.at(u0 + (u1 - u0) * i / nu, z0 - 0.02 + (z1 - z0) * j / nv + (0.05 * rng.random() if 0 < i < nu and 0 < j < nv else 0), out1 + (out0 - out1) * j / nv)
    grid = [[point(i, j) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            c.poly("wares", [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]],
                   [(x + w * a / nu, y + h * b / nv) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))], "ffffff")
    if name == "oranges":
        for k in range(7):
            c.thing("lemon", f.at(u0 + (u1 - u0) * rng.uniform(0.12, 0.88), z0 + (z1 - z0) * 0.55, out0 + (out1 - out0) * 0.45), k * 50, 1.3)


def tajine(f, u, z, out, tint, size=1.0):
    B.cylinder(f.c, f.at(u, z, out), 0.12 * size, 0.17 * size, 0.06 * size, tint, 12)
    B.cylinder(f.c, f.at(u, z + 0.06 * size, out), 0.15 * size, 0.025 * size, 0.2 * size, tint, 12)
    B.cylinder(f.c, f.at(u, z + 0.26 * size, out), 0.03 * size, 0.02 * size, 0.04 * size, tint, 6)


def workshop(f, u0, u1, rng, kind, height, awned):
    """An open shop of one trade. The caller cuts the hole in the wall."""
    c, w, mid = f.c, u1 - u0, (u0 + u1) / 2
    d = {"cafe": 1.7, "veg": 0.9}.get(kind, 1.15)
    c.patch("plaster", f.at(u0, 0, -d), f.u * w, Z * height, B.CLAY)
    c.patch("plaster", f.at(u0, 0, 0), -f.n * d, Z * height, B.CLAY)
    c.patch("plaster", f.at(u1, 0, -d), f.n * d, Z * height, B.CLAY)
    c.patch("wood", f.at(u0, height, -d), f.n * d, f.u * w, B.WALNUT)
    f.box("wood", u0 - 0.1, u1 + 0.1, height, height + 0.2, -0.05, 0.08, B.WALNUT, bottom=True)
    seat = 0.32
    if kind in ("copper", "pottery", "leather"):
        # The artisan sits on a raised floor, almost in the street.
        f.box("wood", u0, u1, 0, seat, -d, 0.02, B.CEDAR)
    if kind == "textile":
        back_wall(f, u0, u1, 0.6, height, -d + 0.02, ["cloths_b", "cloths"], "c9b8a8")
        f.box("wood", u0, u1, 0, 0.72, -0.5, 0.02, B.CEDAR)
        n = int(w / 0.26)
        for i in range(n):
            for k in range(rng.randrange(1, 5)):
                u = u0 + w * (i + 0.5) / n
                f.box("cloth_plain", u - 0.12, u + 0.12, 0.72 + k * 0.075, 0.79 + k * 0.075, -0.44, -0.04, rng.choice(CLOTHES))
        row_of_clothes(f, u0, u1, height - 0.03, 0.06, rng, (0.45, 0.8))
        for u in (u0 - 0.12, u1 + 0.12):
            garments(f, u, 2.45, rng, 0.62)
        for u in (u0 + w * 0.33, u0 + w * 0.67):
            garments(f, u, 2.62, rng, 0.42)
    elif kind == "copper":
        back_wall(f, u0, u1, seat, height, -d + 0.02, ["brass", "brass_low"], "e8d8c0")
        for k, u in enumerate((u0 - 0.3, u1 + 0.3)):
            for z, r in ((1.0, 0.2), (1.5, 0.26), (2.1, 0.3)):
                disc(f, f.at(u, z, 0.05), r, f.n, None, rng.choice(["c9793f", "d9a441", "b8622f"]), "brass")
        for i in range(max(2, int(w / 0.6))):
            u = u0 + 0.3 + i * 0.6
            if u < u1 - 0.1:
                c.thing("moroccan_lantern", f.at(u, height - 0.75 - 0.1 * (i % 2), 0.2 + 0.1 * (i % 2)), rng.uniform(0, 90), 0.62)
        for i, u in enumerate((u0 + 0.2, u0 + 0.55, u1 - 0.55, u1 - 0.2)):
            name = ["brass_pot_01", "brass_vase_02", "brass_pot_02", "brass_vase_04"][i]
            size = B.LIBRARY.size(name)
            c.thing(name, f.at(u, seat, -0.2), rng.uniform(0, 360), min(0.5 / size.z, 0.36 / max(size.x, size.y)))
        for z, u, r in ((0.02, u1 + 0.3, 0.34), (0.05, u1 + 0.32, 0.3)):
            disc(f, f.at(u, 0.36, 0.14 + z), r, (f.n + Z * 0.25).normalized(), None, "c9793f", "brass")
        c.spots.append(["smith", f.at(mid, seat - 0.02, -0.42), f.n])
        c.thing("wooden_stool_02", f.at(mid, seat, -0.52), 0, 0.8)
    elif kind == "leather":
        back_wall(f, u0, u1, seat, height, -d + 0.02, ["leather", "leather_b"], "e6d2c2")
        n = max(3, int(w / 0.42))
        for i in range(n):
            bag(f, f.at(u0 + w * (i + 0.5) / n, height + 0.02 - 0.35 * (i % 2) * 0.4, 0.12 + 0.14 * (i % 2)), rng.uniform(-0.5, 0.5), rng.uniform(0.26, 0.34), rng)
        for u in (u0 - 0.28, u1 + 0.28):
            for z in (2.35, 1.75):
                bag(f, f.at(u, z, 0.03), 0, 0.32, rng)
        slipper_board(f, u0 + 0.05, mid - 0.35, seat + 0.1, 1.35, -0.75, 0.0, rng)
        slipper_board(f, mid + 0.35, u1 - 0.05, seat + 0.1, 1.35, -0.75, 0.0, rng)
        for k, u in enumerate((u0 - 0.3, u1 + 0.32)):
            for j in range(2):
                tint = rng.choice(LEATHERS)
                B.cylinder(c, f.at(u, j * 0.27, 0.26), 0.2, 0.26, 0.13, tint, 12, cap=False)
                B.cylinder(c, f.at(u, j * 0.27 + 0.13, 0.26), 0.26, 0.17, 0.13, tint, 12)
    elif kind == "spices":
        back_wall(f, u0, u1, 0.7, height, -d + 0.02, ["jars"], "e8dccb")
        f.box("wood", u0, u1, 0, 0.62, -0.62, -0.1, B.CEDAR)
        n = max(3, int(w / 0.52))
        order = rng.sample(SPICES, len(SPICES))
        for i in range(n):
            drum(f, u0 + w * (i + 0.5) / n, 0.18 + 0.05 * (i % 2), 0.23, 0.42 + 0.06 * (i % 2), order[i % 8])
            drum(f, u0 + w * (i + 0.5) / n + 0.05, -0.34, 0.21, 0.2, order[(i + 3) % 8], 0.62)
        for i in range(n + 1):
            # Dried peppers and herbs in bunches.
            u = u0 + 0.15 + (w - 0.3) * i / n
            B.cylinder(c, f.at(u, height - 0.55, 0.1), 0.015, 0.09, 0.4, ["9c1f14", "6d7a33", "8a5a2a"][i % 3], 7)
    elif kind == "pottery":
        back_wall(f, u0, u1, seat, height, -d + 0.02, ["plates", "plates_b"], "e8e4dc")
        for u, way in ((u0 - 0.32, -1), (u1 + 0.32, 1)):
            for z, r, name in ((0.9, 0.24, "plate_a"), (1.45, 0.27, "plate_c"), (2.0, 0.24, "plate_b"), (2.5, 0.22, "plate_a")):
                disc(f, f.at(u + 0.04 * (z > 1.6), z, 0.05), r, f.n, name)
        n = max(3, int(w / 0.5))
        for i in range(n):
            disc(f, f.at(u0 + w * (i + 0.5) / n, height + 0.42, 0.06), 0.2, f.n, ["plate_a", "plate_b"][i % 2])
        for u in (u0 + 0.22, u0 + 0.6, u1 - 0.6, u1 - 0.22):
            for k in range(rng.randrange(3, 7)):
                B.cylinder(c, f.at(u, seat + k * 0.055, -0.22), 0.09, 0.16, 0.05, ["f0ece0", "3a5f9e", "dfe7ef"][k % 3], 12, cap=k > 1)
        for i, u in enumerate((u0 - 0.35, u1 + 0.35)):
            tajine(f, u, 0.0, 0.25, ["c86a3a", "2f5fa0"][i], 1.5)
            tajine(f, u, 0.45, 0.25, ["d9a441", "c86a3a"][i], 1.2)
        c.spots.append(["potter", f.at(mid, seat - 0.02, -0.42), f.n])
        c.thing("wooden_stool_02", f.at(mid, seat, -0.52), 0, 0.8)
    elif kind == "veg":
        back_wall(f, u0, u1, 0.9, height, -d + 0.02, ["greens"], "8a8070")
        names, n = ["tomatoes", "greens", "oranges"], max(2, round(w / 0.85))
        shift = rng.randrange(3)
        for i in range(n):
            a, b = u0 + w * i / n + 0.02, u0 + w * (i + 1) / n - 0.02
            tray(f, a, b, 0.62, 0.98, -0.42, 0.18, names[(i + shift) % 3], rng)
            tray(f, a, b, 0.2, 0.45, 0.16, 0.58, names[(i + shift + 1) % 3], rng)
        f.box("wood", u0, u1, 0, 0.6, -0.5, 0.0, B.CEDAR)
        for i in range(n + 1):
            u = u0 + 0.2 + (w - 0.4) * i / n
            for k in range(4):
                B.cylinder(c, f.at(u + 0.05 * (k % 2), height - 0.3 - k * 0.09, 0.12), 0.02, 0.09, 0.12, ["5b7d2f", "7a9a3c", "c9b03a"][i % 3], 7)
    elif kind == "cafe":
        f.rect("arabesque", u0, u1, 0, 1.2, "ffffff", -d + 0.02, 1.5)
        f.box("wood", u0, u1, 1.2, 1.28, -d, -d + 0.08, B.WALNUT)
        f.box("wood", u0 + 0.1, u1 - 0.1, 0, 0.4, -d + 0.05, -d + 0.5, "3f6a5f")
        for k, u in enumerate((mid - 0.62, mid + 0.62)):
            c.spots.append([("tea_a", "tea_b")[k], f.at(u, 0, -0.62), (f.n + f.u * (0.45 if k == 0 else -0.45)).normalized()])
            c.thing("wooden_stool_02", f.at(u, 0, -0.72), 30 * k, 0.95)
        c.thing("small_wooden_table_01", f.at(mid, 0, -0.35), 0, (0.6, 0.8, 1.0))
        top = B.LIBRARY.size("small_wooden_table_01").z
        disc(f, f.at(mid, top + 0.01, -0.35), 0.2, Z.copy(), None, "d9a441", "brass")
        c.thing("brass_pot_01", f.at(mid, top + 0.02, -0.35), 40, 0.2 / B.LIBRARY.size("brass_pot_01").z)
        for a in (0.6, 2.4, 4.2):
            B.cylinder(c, f.at(mid + 0.13 * math.cos(a), top + 0.02, -0.35 + 0.13 * math.sin(a)), 0.022, 0.028, 0.08, "b8742a", 8)
        for u in (u0 + 0.35, u1 - 0.35):
            B.lantern(c, f.at(u, height, -0.4), 0.7)
    for side, u in ((-1, u0), (1, u1)):
        if kind in ("spices", "veg", "cafe"):
            a, b = (u - 0.5, u - 0.02) if side < 0 else (u + 0.02, u + 0.5)
            f.box("wood", a, b, 0.05, height - 0.1, 0.01, 0.07, rng.choice([B.TEAL, B.BURGUNDY, B.CEDAR]))
    if awned:
        canvas(f, u0 - 0.3, u1 + 0.3, height + 0.5, rng.choice(["c8606a", "a8323a", "d98a8a", "c9a25a", "3f7d6a"]) if kind != "veg" else rng.choice(["d9808a", "c8505a"]), rng)


def canvas(f, u0, u1, z, tint, rng, reach=0.78):
    """The faded red and pink awnings of the pictures: plain canvas, scalloped edge."""
    c, n, stripe = f.c, max(4, round((u1 - u0) / 0.3)), rng.random() < 0.5
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        tone = tint if not (stripe and i % 2) else "efe2cf"
        prev = None
        for t in (0.0, 0.5, 1.0):
            out, high = reach * t, z - 0.42 * t - 0.06 * math.sin(math.pi * t)
            if prev:
                q = [f.at(a, high, out), f.at(b, high, out), f.at(b, prev[1], prev[0]), f.at(a, prev[1], prev[0])]
                c.poly("cloth_plain", q, [(p.x + p.y, p.z) for p in q], tone)
                c.poly("cloth_plain", q[::-1], [(p.x + p.y, p.z) for p in q[::-1]], tone)
            prev = (out, high)
        q = [f.at((a + b) / 2, prev[1] - 0.2, reach + 0.005), f.at(b, prev[1] - 0.13, reach), f.at(b, prev[1], reach), f.at(a, prev[1], reach), f.at(a, prev[1] - 0.13, reach)]
        c.poly("cloth_plain", q, [(p.x + p.y, p.z) for p in q], tone)
        c.poly("cloth_plain", q[::-1], [(p.x + p.y, p.z) for p in q[::-1]], tone)
    for u in (u0 + 0.04, u1 - 0.04):
        p, q = f.at(u, z - 0.95, 0.02), f.at(u, z - 0.45, reach - 0.02)
        for face in ([p, p + Z * 0.035, q + Z * 0.035, q], [q, q + Z * 0.035, p + Z * 0.035, p]):
            c.poly("paint", face, [(0, 0)] * 4, B.IRON)


# --- Upper floors ---------------------------------------------------------------

def balcony(f, cx, z, width=2.2, reach=0.72):
    """A carved cedar balcony on beams, under its own small roof."""
    a, b = cx - width / 2, cx + width / 2
    for i in range(6):
        u = a + 0.12 + (width - 0.24) * i / 5
        f.box("wood", u - 0.05, u + 0.05, z - 0.16, z, 0, reach - 0.06, B.WALNUT, bottom=True)
        f.box("wood", u - 0.045, u + 0.045, z - 0.32, z - 0.16, 0, reach * 0.55, B.CEDAR, bottom=True)
    f.box("wood", a, b, z, z + 0.07, 0, reach, B.WALNUT, bottom=True)
    f.box("wood", a, b, z + 0.07, z + 0.32, reach - 0.05, reach, B.CEDAR)
    f.box("wood", a - 0.02, b + 0.02, z + 0.92, z + 1.0, reach - 0.08, reach + 0.03, B.WALNUT, bottom=True)
    n = round(width / 0.15)
    for i in range(n + 1):
        u, r = a + width * i / n, 0.022 if i % (n // 2) else 0.05
        f.box("wood", u - r, u + r, z + 0.32, z + 0.92, reach - 0.055 - r, reach - 0.055 + r, "6f4527")
    for u in (a, b - 0.05):
        f.box("wood", u, u + 0.05, z + 0.07, z + 0.32, 0, reach, B.CEDAR)
        f.box("wood", u, u + 0.05, z + 0.92, z + 1.0, 0, reach, B.WALNUT, bottom=True)
        for k in range(1, 4):
            f.box("wood", u + 0.01, u + 0.05, z + 0.32, z + 0.92, reach * k / 4 - 0.02, reach * k / 4 + 0.02, "6f4527")
        f.box("wood", u - 0.01, u + 0.06, z + 1.0, z + 2.15, reach - 0.09, reach - 0.02, B.WALNUT)
    f.rect("wood", cx - 0.45, cx + 0.45, z + 0.07, z + 1.95, "4a2f20", 0.02)
    f.box("wood", a - 0.12, b + 0.12, z + 2.15, z + 2.23, 0, reach + 0.08, B.WALNUT, bottom=True)
    f.strip("eave", a - 0.15, b + 0.15, z + 2.23, z + 2.6, 0.02, lean=reach + 0.08)


def jetty(f, u0, u1, z, top, tint, rng, reach=0.42):
    """An upper floor that leans over the street on cedar beams, so houses almost touch."""
    c, n = f.c, max(3, round((u1 - u0) / 0.55))
    for i in range(n + 1):
        u = u0 + 0.08 + (u1 - u0 - 0.16) * i / n
        f.box("wood", u - 0.06, u + 0.06, z - 0.18, z, 0, reach + 0.08, B.CEDAR, bottom=True)
    f.box("plaster", u0, u1, z, top, 0, reach, tint, step=1.6)
    c.patch("wood", f.at(u0, z, 0), f.u * (u1 - u0), f.n * reach, B.WALNUT, 9)
    front = B.Frame(c, f.at(0, 0, reach), f.u)
    count = 2 if u1 - u0 > 4.2 else 1
    for i in range(count):
        B.window(front, u0 + (u1 - u0) * (i + 1) / (count + 1), z + 0.75, 0.75, min(1.2, top - z - 1.2), canopy=rng.random() < 0.5)


def dish(c, base, turn, r=0.38):
    """A satellite dish, on every roof of the real medina."""
    normal = Vector((math.sin(turn), -math.cos(turn), 0.55)).normalized()
    B.cylinder(c, base, 0.025, 0.025, 0.6, "8d8a84", 6)
    f = B.Frame(c, base, Vector((1, 0, 0)))
    disc(f, base + Z * 0.7, r, normal, None, "d8d4c8", "paint", 0.35)
    disc(f, base + Z * 0.7, r, -normal, None, "9a958a", "paint", -0.35)
    B.cable(c, base + Z * 0.7, base + Z * 0.7 + normal * 0.42, 0.0, "6a6660", 0.012, 1)


def laundry(c, y, z, half, rng):
    """Washing between two houses, high above the street."""
    a, b = Vector((-half, y, z)), Vector((half, y + rng.uniform(-0.8, 0.8), z + rng.uniform(-0.2, 0.2)))
    B.cable(c, a, b, 0.12, "d8d2c4", 0.008, 8)
    s = 0.08
    while s < 0.88:
        w = rng.uniform(0.09, 0.2)
        dip = 0.48 * (s + w / 2) * (1 - s - w / 2)
        p, q = a.lerp(b, s), a.lerp(b, min(0.94, s + w))
        drape(c, p, q, -dip, rng.uniform(0.4, 0.95), rng.choice(["f0ede6", "8fb0c4", "f0ede6", "b3202c", "d9c7a5", "3a5f7e", "d8892a", "c9c4ba"]), rng, 2, 0.04, 2)
        s += w + rng.uniform(0.02, 0.1)


# --- Openings to what the walls hide -----------------------------------------------

def orange_tree(c, base, rng, size=1.0):
    B.cylinder(c, base, 0.26 * size, 0.34 * size, 0.45 * size, "b0633a", 12)
    B.cylinder(c, base + Z * 0.4 * size, 0.05 * size, 0.04 * size, 0.95 * size, "6b5138", 7, cap=False)
    middle = base + Z * 1.95 * size
    for i in range(150):
        a, h = i * 2.39996, 1 - 2 * (i + 0.5) / 150
        out = Vector((math.cos(a) * math.sqrt(1 - h * h), math.sin(a) * math.sqrt(1 - h * h), h))
        at = middle + Vector((out.x * 0.68, out.y * 0.68, out.z * 0.82)) * size * rng.uniform(0.72, 1.05)
        side = (out.cross(Z) if abs(out.z) < 0.95 else Vector((1, 0, 0))).normalized()
        side = (side + Vector((rng.uniform(-.6, .6), rng.uniform(-.6, .6), rng.uniform(-.6, .6)))).normalized() * 0.13 * size
        up = (Z * 0.6 + out * 0.35 + Vector((rng.uniform(-.5, .5), rng.uniform(-.5, .5), 0))).normalized() * 0.2 * size
        tint = rng.choice(["3f6b2a", "4f7d30", "5f8f3a", "35582a"])
        for face, normal in (([at - side, at - up * 0.6, at + side, at + up], out), ([at + up, at + side, at - up * 0.6, at - side], out)):
            c.normals[len(c.faces)] = [normal] * 4
            c.poly("paint", face, [(0, 0)] * 4, tint)
        if i % 13 == 0:
            B.cylinder(c, at + out * 0.05, 0.02, 0.055, 0.05, "e8861a", 7)
            B.cylinder(c, at + out * 0.05 + Z * 0.05, 0.055, 0.015, 0.05, "e8861a", 7)


def riad(f, u0, u1, rng, deep=7.5):
    """A courtyard behind an open door: zellige, carved arcade, fountain and orange trees."""
    c, w, mid = f.c, u1 - u0, (u0 + u1) / 2
    a = B.Arch(mid, 1.35, 1.9, 1.62)
    f.ring(a, 0, 0.36, 0.05, "carved", "efe6d2")
    f.reveal(a, 0.45, "carved", "efe6d2", out=0.05)
    f.box("wood", mid - 2.35, mid + 2.35, a.top + 0.55, a.top + 0.68, 0, 0.62, B.WALNUT, bottom=True)
    f.strip("eave", mid - 2.4, mid + 2.4, a.top + 0.68, a.top + 1.1, 0.02, lean=0.66)
    for s in (-1, 1):
        l, r = sorted((mid + s * 1.36, mid + s * 2.3))
        f.wall("arabesque", l, r, 0, 1.4, "ffffff", out=0.04)
        # Door leaves folded back into the passage.
        leaf = B.Frame(c, f.at(mid - 1.33, 0, -0.05), -f.n) if s < 0 else B.Frame(c, f.at(mid + 1.33, 0, -1.25), f.n)
        leaf.wall("wood", 0, 1.2, 0, 2.7, B.CEDAR)
    near, far = -0.45, -deep
    c.patch("arabesque", f.at(u0, 0.01, far), f.u * w, f.n * (deep + 0.45), "b8c4cc", 1.5)
    back = B.Frame(c, f.at(0, 0, far), f.u)
    arches = [B.Arch(mid + k * 2.3, 0.72, 1.85, 0.88) for k in (-1, 0, 1)]
    back.wall("arabesque", u0, u1, 0, 1.4, "ffffff", arches)
    back.wall("carved", u0, u1, 1.4, 4.2, "f2ead8", arches)
    for x in arches:
        back.ring(x, 0, 0.16, 0.04, "carved", "fff8e6")
        back.reveal(x, 0.9, "carved", "e6dcc6")
        back.wall("wood", x.cx - 0.95, x.cx + 0.95, 0, x.top, "5a3a26", out=-0.9)
    back.strip("corbel", u0, u1, 4.2, 4.7, 0.03)
    back.strip("eave", u0, u1, 4.75, 5.15, 0.02, lean=0.7)
    for u, facing in ((u0, -f.n), (u1, f.n)):
        side = B.Frame(c, f.at(u, 0, near if u == u0 else far), facing)
        side.wall("arabesque", 0, deep - 0.45, 0, 1.4, "ffffff")
        side.wall("carved", 0, deep - 0.45, 1.4, 4.2, "f2ead8")
        side.strip("eave", 0, deep - 0.45, 4.2, 4.6, 0.02, lean=0.5)
    inside = B.Frame(c, f.at(u1, 0, near), -f.u)
    inside.wall("plaster", 0, w, 0, 4.4, B.CREAM, [B.Arch(w / 2, 1.35, 1.9, 1.62)])
    # The fountain: an eight-sided basin and a marble cup.
    heart = f.at(mid, 0, -deep * 0.52)
    B.cylinder(c, heart, 1.0, 1.0, 0.42, "ffffff", 8, "arabesque", cap=False)
    B.cylinder(c, heart + Z * 0.42, 1.06, 1.06, 0.06, "f2eee4", 8)
    B.cylinder(c, heart + Z * 0.485, 0.86, 0.86, 0.004, "3f7f8c", 8)
    B.cylinder(c, heart + Z * 0.42, 0.13, 0.1, 0.5, "f2eee4", 10)
    B.cylinder(c, heart + Z * 0.9, 0.14, 0.48, 0.16, "f2eee4", 14)
    B.cylinder(c, heart + Z * 1.06, 0.03, 0.02, 0.22, "cfe6ea", 6)
    for u, k in ((mid - 1.9, 0.42), (mid + 1.9, 0.42), (mid - 2.3, 0.8), (mid + 2.3, 0.8)):
        orange_tree(c, f.at(u, 0, -deep * k), rng, 0.95)
    return a


def tannery(f, u0, u1, rng, deep=11.0):
    """The dye pits seen over a low wall, with hides drying behind."""
    c, w = f.c, u1 - u0
    hole = B.Rect((u0 + u1) / 2, w / 2, 0.95, 3.5)
    f.box("plaster", u0, u1, 0.9, 0.98, -0.35, 0.06, "d8c39c")
    f.box("wood", u0 - 0.1, u1 + 0.1, 3.5, 3.72, -0.3, 0.1, B.WALNUT, bottom=True)
    for u in (u0 + w / 3, u0 + 2 * w / 3):
        f.box("wood", u - 0.07, u + 0.07, 0.98, 3.5, -0.2, -0.06, B.CEDAR)
    wide0, wide1, floor = u0 - 2.0, u1 + 2.0, -0.05
    c.patch("plaster", f.at(wide0, floor, -deep), f.u * (wide1 - wide0), f.n * (deep - 0.35), "a8705a", 1.6)
    back = B.Frame(c, f.at(0, 0, -0.35), f.u)
    for row in range(6):
        out, r = -1.75 - row * 1.55, 0.7
        rise = row * 0.16
        n = int((wide1 - wide0) / 1.62)
        for i in range(n):
            u = wide0 + 0.85 + i * 1.62 + (0.8 if row % 2 else 0)
            if u > wide1 - 0.6:
                continue
            at = f.at(u, floor + rise, out)
            sides = 14
            tint = rng.choice(["8a2416", "b5651d", "d9b13b", "5a2a18", "e6dcc8", "7a1f2a", "c9862e", "4a3a30", "b8482a"])
            B.cylinder(c, at - Z * (rise + 0.02), r + 0.12, r + 0.06, 0.5, "b98468", sides, "plaster", cap=False)
            ring = [Vector((math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides), 0)) for k in range(sides + 1)]
            top = Z * (0.48 - rise)
            for k in range(sides):
                p, q = ring[k], ring[k + 1]
                e = at + top
                c.poly("plaster", [e + p * (r + 0.06), e + q * (r + 0.06), e + q * (r - 0.1), e + p * (r - 0.1)], [(0, 0), (0.1, 0), (0.1, 0.05), (0, 0.05)], "c99a7c")
                c.poly("plaster", [e + p * (r - 0.1), e + q * (r - 0.1), e + q * (r - 0.1) - Z * 0.14, e + p * (r - 0.1) - Z * 0.14], [(0, 0), (0.1, 0), (0.1, 0.05), (0, 0.05)], "8a5a48")
                c.poly("paint", [e + p * (r - 0.09) - Z * 0.12, e + q * (r - 0.09) - Z * 0.12, e - Z * 0.12], [(0, 0)] * 3, tint)
    end = B.Frame(c, f.at(0, 0, -deep), f.u)
    end.wall("plaster", wide0, wide1, floor, 6.4, "d8b98a")
    for z in (2.0, 3.6, 5.1):
        u = wide0 + 0.4
        while u < wide1 - 0.8:
            step = rng.uniform(0.6, 0.95)
            drape(c, end.at(u, 0, 0.12), end.at(u + step, 0, 0.12), z + 0.9, rng.uniform(0.8, 1.15), rng.choice(["d9b26a", "c98a4a", "a8552a", "e6d2a8", "8a2f1e"]), rng, 2, 0.05, 2)
            u += step + 0.1
    for u, facing in ((wide0, -f.n), (wide1, f.n)):
        side = B.Frame(c, f.at(u, 0, -0.35 if u == wide0 else -deep), facing)
        side.wall("plaster", 0, deep - 0.35, floor, 6.4, B.CREAM)
    c.spots.append(["tanner", f.at((u0 + u1) / 2 - 0.9, floor, -1.0), f.u])
    return hole


def tube(c, a, b, r0, r1, tint, sides=8):
    """A straight piece of pipe between two places."""
    way = (b - a).normalized()
    side = way.cross(Z if abs(way.z) < 0.9 else Vector((1, 0, 0))).normalized()
    up = side.cross(way)
    ring = [side * math.cos(2 * math.pi * i / sides) + up * math.sin(2 * math.pi * i / sides) for i in range(sides + 1)]
    for p, q in zip(ring, ring[1:]):
        c.normals[len(c.faces)] = [q, p, p, q]
        c.poly("brass", [a + q * r0, a + p * r0, b + p * r1, b + q * r1], [(0, 0)] * 4, "e6dcc6")


def teapot(c, at):
    """The silver teapot of the mint tea: round belly, high lid, curved spout and handle."""
    rows = [(0.045, 0.0), (0.075, 0.03), (0.085, 0.07), (0.070, 0.115), (0.045, 0.14), (0.048, 0.15), (0.035, 0.175), (0.012, 0.195), (0.014, 0.205), (0.0, 0.225)]
    for (r0, z0), (r1, z1) in zip(rows, rows[1:]):
        B.cylinder(c, at + Z * z0, r0, r1, z1 - z0, "e6dcc6", 16, "brass", cap=False)
    for way, pts, r in ((-1, [(0.07, 0.05), (0.12, 0.075), (0.145, 0.12), (0.175, 0.15)], 0.014), (1, [(0.055, 0.13), (0.115, 0.135), (0.13, 0.09), (0.075, 0.045)], 0.007)):
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            tube(c, at + Vector((way * x0, 0, z0)), at + Vector((way * x1, 0, z1)), r, r * 0.88, "e6dcc6")
