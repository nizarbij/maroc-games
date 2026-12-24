"""Builds the Medina kit and chunks in Blender and exports one .glb per chunk.

blender -b --factory-startup -P build_medina.py -- <project folder> [chunk names]

Units are metres. x is across the street, y is forwards, z is up.
Everything is made from small functions (door, shop, arch...), placed on a
"Frame": a wall with its own u (right), z (up) and out (towards the viewer).
Each chunk becomes one mesh with one surface per material, which keeps draw
calls low. Vertex colours hold the paint tint multiplied by baked soft shadow.
"""
import json
import math
import pathlib
import random
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import goods
import souk

ROOT = pathlib.Path(sys.argv[sys.argv.index("--") + 1])
OUT = ROOT / "maps/medina/models"
OUT.mkdir(parents=True, exist_ok=True)
LIBRARY = goods.Library(ROOT / "tools/art/goods.json")

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
STREET_X = 2.4          # inner face of street walls: three lanes of 1.2 m and little more, as in Fez
DERB_X = 2.05           # the same in a derb, a small residential street
LINE = 0.6              # lines between the lanes
TILE = {"plaster": 3.5, "wood": 1.8, "paving": 3.2, "brick": 1.7, "arabesque": 4.6, "paint": 1.0, "carved": 1.5}
# Strips of zellige_trim.png: top pixel, height, metres covered by one repeat of U.
TRIM = {"lattice_h": (0, 160, 4.7), "lattice_v": (168, 160, 2.75), "corbel": (336, 160, 3.5),
        "eave": (510, 44, 2.75), "scallop": (576, 96, 3.4)}
# Single images of the same sheet: x, y, width, height.
CELL = {"window": (2, 686, 204, 332), "green_star": (226, 686, 316, 316), "blue_star": (562, 686, 316, 316),
        "rosette": (890, 686, 124, 124)}

OCHRE, PINK, CREAM, WHITE = "dfbf8c", "d9a888", "eedfbd", "f3efe4"
# Fez el-Bali is mostly pale lime wash gone yellow; strong colours are the exception.
WALLS = [CREAM, "f0e6cf", CREAM, WHITE, "e9dab8", OCHRE, "f0e6cf", PINK]
SAND, CLAY = "cfae83", "c08a62"
WALNUT, CEDAR, BURGUNDY, TEAL = "8a5a34", "a8713f", "6e2523", "2f6b66"
GREEN, DARK, IRON, BRASS = "2f6e52", "2a211c", "2b2b2e", "d9a441"
STONE, STONE_GREY, STONE_LINE = "c3b9a8", "aeaaa3", "e6dcc6"


def rgb(code):
    """Hex colour to linear light, which is what glTF vertex colours store."""
    c = [int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


class Chunk:
    def __init__(self):
        self.verts, self.faces, self.uvs, self.mats, self.tints = [], [], [], [], []
        self.normals, self.objects = {}, {}
        self.spots = []
        self.doors = []         # who works where: [person, place, facing], for the chunk scenes

    def thing(self, name, at, turn=0.0, scale=1.0, high=False, tilt=0.0, tint="ffffff"):
        """A scanned object from the shared library, standing at `at`."""
        first = len(self.faces)
        for points, uvs, normals in LIBRARY.triangles(name, at, turn, scale, high, tilt):
            self.normals[len(self.faces)] = normals
            self.objects[len(self.faces)] = first
            self.poly("goods", points, uvs, tint)

    def cloth(self, index, rows, tint="ffffff", rug=True, turned=False):
        """Fabric over a grid of points. Rugs 0 to 3 hang whole, canvases 0 to 3 repeat."""
        n, m = len(rows) - 1, len(rows[0]) - 1
        grid = [[Vector(p) for p in row] for row in rows]
        slope = lambda j, i: ((grid[j][min(i + 1, m)] - grid[j][max(i - 1, 0)]).cross(grid[min(j + 1, n)][i] - grid[max(j - 1, 0)][i])).normalized()
        for j in range(n):
            for i in range(m):
                k = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                uvs = []
                for a, b in k:
                    s, t = b / m, a / n
                    if turned:
                        s, t = t, s
                    uvs.append(((index + 0.004 + 0.992 * s) / 4, (0.335 + 0.664 * t) if rug else (0.002 + 0.329 * t)))
                self.normals[len(self.faces)] = [slope(a, b) for a, b in k]
                self.poly("cloth", [grid[a][b] for a, b in k], uvs, tint)

    def poly(self, mat, points, uvs, tint):
        start = len(self.verts)
        self.verts += [Vector(p) for p in points]
        self.faces.append(tuple(range(start, start + len(points))))
        self.uvs.append(uvs)
        self.mats.append(mat)
        self.tints.append(rgb(tint))

    def patch(self, mat, o, a, b, tint, step=1.5, uv=None):
        """Rectangle o, o+a, o+a+b, o+b, facing a x b, split so shadows can be baked."""
        na, nb = max(1, round(a.length / step)), max(1, round(b.length / step))
        size = TILE.get(mat, 1.0)
        if uv is None:
            uv = lambda s, t: (s * a.length / size + (o.x + o.y) / size, t * b.length / size + o.z / size)
        for i in range(na):
            for j in range(nb):
                q = [(i / na, j / nb), ((i + 1) / na, j / nb), ((i + 1) / na, (j + 1) / nb), (i / na, (j + 1) / nb)]
                self.poly(mat, [o + a * s + b * t for s, t in q], [uv(s, t) for s, t in q], tint)


class Rect:
    """Rectangular opening in a wall."""
    def __init__(self, cx, half_width, z0, z1):
        self.cx, self.hw, self.z0, self.z1 = cx, half_width, z0, z1
        self.breaks = [z0, z1]

    def half(self, z):
        return self.hw if self.z0 - 1e-6 <= z <= self.z1 + 1e-6 else 0.0


class Arch:
    """Horseshoe arch: straight jambs, then a slightly pointed circle wider than them."""
    def __init__(self, cx, jamb, spring, radius, point=0.05, grow=0.0, n=14, z0=0.0):
        self.cx, self.spring, self.z0 = cx, spring, z0
        self.centre = spring + math.sqrt(radius ** 2 - jamb ** 2)
        self.args = (cx, jamb, spring, radius, point)
        a0 = -math.acos(jamb / radius)
        self.points = []
        for i in range(n + 1):
            s = i / n
            a = a0 + (math.pi / 2 - a0) * s
            r = radius * (1 + point * s ** 6) + grow
            self.points.append((r * math.cos(a), self.centre + r * math.sin(a)))
        self.points[-1] = (0.0, self.points[-1][1])
        self.jamb = jamb if grow == 0.0 else self.points[0][0]
        self.top = self.points[-1][1]
        self.breaks = [z0] + [p[1] for p in self.points]

    def grown(self, amount):
        cx, jamb, spring, radius, point = self.args
        return Arch(cx, jamb, spring, radius, point, amount, z0=self.z0)

    def half(self, z):
        if z < self.z0 or z > self.top:
            return 0.0
        if z <= self.points[0][1]:
            return self.jamb
        for (w0, z0), (w1, z1) in zip(self.points, self.points[1:]):
            if z <= z1 + 1e-9:
                return w0 + (w1 - w0) * (z - z0) / max(z1 - z0, 1e-9)
        return 0.0

    def path(self, jambs=True):
        """(u, z) from the bottom left, over the top, to the bottom right."""
        left = [(self.cx - w, z) for w, z in self.points]
        right = [(self.cx + w, z) for w, z in reversed(self.points[:-1])]
        if jambs:
            left = [(self.cx - self.jamb, self.z0)] + left
            right = right + [(self.cx + self.jamb, self.z0)]
        return left + right


class Frame:
    def __init__(self, chunk, origin, u_dir):
        self.c, self.o, self.u, self.n = chunk, Vector(origin), u_dir, u_dir.cross(Z)

    def at(self, u, z, out=0.0):
        return self.o + self.u * u + Z * z + self.n * out

    def rect(self, mat, u0, u1, z0, z1, tint, out=0.0, step=1.5, uv=None):
        self.c.patch(mat, self.at(u0, z0, out), self.u * (u1 - u0), Z * (z1 - z0), tint, step, uv)

    def cell(self, name, u0, u1, z0, z1, out, tint="ffffff"):
        x, y, w, h = CELL[name]
        self.rect("trim", u0, u1, z0, z1, tint, out, 9,
                  lambda s, t: ((x + w * s) / 1024, 1 - (y + h * (1 - t)) / 1024))

    def strip(self, name, u0, u1, z0, z1, out, tint="ffffff", vertical=False, lean=0.0):
        """A repeating band. `lean` pushes the bottom edge outwards, for sloping roofs."""
        if name == "eave" and tint == "ffffff":
            tint = "86c79c"
        if lean and z1 - z0 + lean > 0.5:
            # Sloping roofs need several rows of tiles, not one stretched row.
            n = max(1, round(math.hypot(z1 - z0, lean) / 0.24))
            for i in range(n):
                low, high = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
                self.strip(name, u0, u1, low, high, out + lean * (n - 1 - i) / n, tint, lean=lean / n)
            return
        y, h, metres = TRIM[name]
        v = lambda t: 1 - (y + 2 + (h - 4) * (1 - t)) / 1024
        length = (z1 - z0) if vertical else (u1 - u0)
        uv = (lambda s, t: (t * length / metres, v(s))) if vertical else (lambda s, t: (s * length / metres, v(t)))
        a, b = self.u * (u1 - u0), Z * (z1 - z0) - self.n * lean
        self.c.patch("trim", self.at(u0, z0, out + lean), a, b, tint, 2.0, uv)

    def box(self, mat, u0, u1, z0, z1, out0, out1, tint, step=9, bottom=False):
        w, h, d = self.u * (u1 - u0), Z * (z1 - z0), self.n * (out1 - out0)
        c = self.c
        c.patch(mat, self.at(u0, z0, out1), w, h, tint, step)
        c.patch(mat, self.at(u0, z0, out0), d, h, tint, step)
        c.patch(mat, self.at(u1, z0, out1), -d, h, tint, step)
        c.patch(mat, self.at(u0, z1, out1), w, -d, tint, step)
        if bottom:
            c.patch(mat, self.at(u0, z0, out0), w, d, tint, step)

    def wall(self, mat, u0, u1, z0, z1, tint, openings=(), out=0.0, step=1.5):
        """Flat wall with holes: cut into horizontal slices, each skipping the holes."""
        rows = {z0, z1}
        count = max(1, round((z1 - z0) / step))
        rows |= {z0 + (z1 - z0) * i / count for i in range(count + 1)}
        for op in openings:
            rows |= {z for z in op.breaks if z0 < z < z1}
        rows = sorted(rows)
        rows = [z for i, z in enumerate(rows) if i == 0 or z - rows[i - 1] > 0.004]
        size = TILE[mat]
        shift = self.o.x + self.o.y
        for low, high in zip(rows, rows[1:]):
            mid = (low + high) / 2
            active = sorted((op for op in openings if op.half(mid) > 0), key=lambda op: op.cx)
            left = [(u0, u0)] + [(op.cx + op.half(low + 1e-4), op.cx + op.half(high - 1e-4)) for op in active]
            right = [(op.cx - op.half(low + 1e-4), op.cx - op.half(high - 1e-4)) for op in active] + [(u1, u1)]
            for (l0, l1), (r0, r1) in zip(left, right):
                n = max(1, round((r0 - l0) / step))
                for i in range(n):
                    f, g = i / n, (i + 1) / n
                    q = [(l0 + (r0 - l0) * f, low), (l0 + (r0 - l0) * g, low),
                         (l1 + (r1 - l1) * g, high), (l1 + (r1 - l1) * f, high)]
                    self.c.poly(mat, [self.at(u, z, out) for u, z in q],
                                [((u + shift) / size, z / size) for u, z in q], tint)

    def reveal(self, arch, depth, mat, tint, out=0.0, jambs=True):
        """Inside faces of an arch."""
        path = arch.path(jambs)
        along = 0.0
        for (ua, za), (ub, zb) in zip(path, path[1:]):
            o, b = self.at(ua, za, out), self.at(ub, zb, out) - self.at(ua, za, out)
            size, start, length = TILE[mat], along, b.length
            self.c.patch(mat, o, -self.n * depth, b, tint, 1.3,
                         lambda s, t: (s * depth / size, (start + t * length) / size))
            along += length

    def ring(self, arch, inner, outer, out, mat, tint, strip=None):
        """Band that follows an arch, from `inner` to `outer` metres outside it."""
        a, b = arch.grown(inner).path(False), arch.grown(outer).path(False)
        lengths = [0.0]
        for (u0, z0), (u1, z1) in zip(b, b[1:]):
            lengths.append(lengths[-1] + math.hypot(u1 - u0, z1 - z0))
        if strip:
            y, h, metres = TRIM[strip]
            repeats = max(1, round(lengths[-1] / metres * 8)) / 8
            uv = lambda s, k: (lengths[k] / lengths[-1] * repeats, 1 - (y + 2 + (h - 4) * (1 - s)) / 1024)
        else:
            uv = lambda s, k: (s * (outer - inner) / TILE[mat], lengths[k] / TILE[mat])
        for k in range(len(a) - 1):
            pts = [b[k], a[k], a[k + 1], b[k + 1]]
            self.c.poly(mat, [self.at(u, z, out) for u, z in pts], [uv(1, k), uv(0, k), uv(0, k + 1), uv(1, k + 1)], tint)


# --- Small props --------------------------------------------------------------

def cylinder(c, centre, r0, r1, height, tint, sides=8, mat="paint", cap=True):
    """Cylinder, cone or pot, standing on `centre`."""
    ring = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    low = [centre + Vector((x * r0, y * r0, 0)) for x, y in ring]
    high = [centre + Vector((x * r1, y * r1, height)) for x, y in ring]
    for i in range(sides):
        j = (i + 1) % sides
        pts = [low[i], low[j], high[j], high[i]] if r1 > 0.001 else [low[i], low[j], high[i]]
        if sides >= 8:
            slope = (r0 - r1) / max(height, 1e-4)
            around = [Vector((x, y, slope)).normalized() for x, y in (ring[i], ring[j])]
            c.normals[len(c.faces)] = [around[0], around[1], around[1], around[0]][:len(pts)] if len(pts) == 4 else [around[0], around[1], around[0]]
        c.poly(mat, pts, [(0, 0), (1, 0), (1, 1), (0, 1)][:len(pts)], tint)
    if cap and r1 > 0.001:
        c.poly(mat, high, [(0, 0)] * sides, tint)


def cable(c, a, b, sag=0.5, tint=IRON, r=0.018, n=8):
    pts = [a.lerp(b, i / n) - Z * sag * 4 * (i / n) * (1 - i / n) for i in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        side = (q - p).cross(Z).normalized() * r
        for o in (side, -side):
            c.poly("paint", [p - o, q - o, q + o, p + o][::1], [(0, 0)] * 4, tint)
        c.poly("paint", [p - Z * r, q - Z * r, q + Z * r, p + Z * r], [(0, 0)] * 4, tint)
        c.poly("paint", [p + Z * r, q + Z * r, q - Z * r, p - Z * r], [(0, 0)] * 4, tint)


def lantern(c, top, size=1.0):
    """A pierced metal lantern with coloured glass, from a real one."""
    cylinder(c, top - Z * 0.25 * size, 0.008, 0.008, 0.25 * size, IRON, 4, cap=False)
    c.thing("moroccan_lantern", top - Z * 0.8 * size, 20, 1.0 * size, True)


def umbrella(c, base, pattern, r=1.35, height=2.45):
    cylinder(c, base, 0.025, 0.025, height + 0.3, WHITE, 8)
    n, rows = 16, []
    for t in (0.0, 0.04, 0.35, 0.7, 1.0):
        radius = r * (1 - t) + 0.02
        rows.append([base + Vector((math.cos(2 * math.pi * i / n) * radius, math.sin(2 * math.pi * i / n) * radius,
                                    height - 0.2 * (t == 0) + 0.45 * t - (0.05 if i % 2 and t < 0.5 else 0))) for i in range(n + 1)])
    c.cloth(pattern, rows, rug=False)


def cafe_set(c, base, turn=0.0):
    c.thing("small_wooden_table_01", base, turn, (0.9, 1.2, 1.3), True)
    for a in (20, 160, 265):
        k = math.radians(a + turn)
        c.thing("plastic_monobloc_chair_01", base + Vector((math.cos(k) * 0.85, math.sin(k) * 0.75, 0)), a + turn + 90, 1.0, True)


def plant(c, base, size=1.0):
    c.thing("planter_pot_clay", base, 0, 2.0 * size)
    for i in range(16):
        a, up = i * 2.4, 0.55 + 0.45 * ((i * 7) % 16) / 16
        out = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-math.sin(a), math.cos(a), 0))
        root = base + Z * 0.38 * size
        spine = [root + (out * (0.62 - 0.38 * up) * t * (0.5 + 0.7 * t) + Z * (1.05 * up * t - 0.42 * t ** 3 * (1.2 - up))) * size for t in (0, 0.3, 0.6, 0.85, 1.0)]
        wide = [0.012, 0.05, 0.062, 0.035, 0.0]
        tint = ("4c6e35", "5f7f3e", "3c5a2e", "6d8a48")[i % 4]
        for k in range(4):
            p, q, w0, w1 = spine[k], spine[k + 1], wide[k] * size, wide[k + 1] * size
            for flip in (1, -1):
                pts = [p + side * w0 * flip, q + side * w1 * flip, q + Z * -0.012, p + Z * -0.012]
                normal = (out * 0.5 * -1 + Z + side * 0.35 * flip).normalized()
                for face, sign in ((pts, 1), (pts[::-1], -1)):
                    c.normals[len(c.faces)] = [normal] * 4
                    c.poly("paint", face, [(0, 0)] * 4, tint)


def spice_sack(c, base, tint, r=0.27):
    """Burlap sack with a rolled rim and a heap of spice."""
    rows = [(0.86, 0.0), (1.04, 0.12), (1.0, 0.3), (0.94, 0.42), (1.06, 0.46), (1.0, 0.50), (0.86, 0.47)]
    for (r0, z0), (r1, z1) in zip(rows, rows[1:]):
        cylinder(c, base + Z * z0, r * r0, r * r1, z1 - z0, "a98d62", 16, "cloth_plain", cap=False)
    heap = [(0.88, 0.46), (0.62, 0.62), (0.3, 0.74), (0.0, 0.80)]
    for (r0, z0), (r1, z1) in zip(heap, heap[1:]):
        cylinder(c, base + Z * z0, r * r0, r * r1, z1 - z0, tint, 16, cap=False)


# --- Kit pieces, placed on a wall Frame ---------------------------------------

def studded_door(f, cx, width=1.3, height=2.5, tint=CEDAR, surround=CREAM, canopy=True):
    hw = width / 2
    f.box("plaster", cx - hw - 0.22, cx - hw, 0, height, 0, 0.12, surround)
    f.box("plaster", cx + hw, cx + hw + 0.22, 0, height, 0, 0.12, surround)
    f.box("plaster", cx - hw - 0.22, cx + hw + 0.22, height, height + 0.3, 0, 0.12, surround)
    f.cell("blue_star", cx - hw - 0.12, cx + hw + 0.12, height + 0.3, height + 0.72, 0.03)
    f.rect("wood", cx - hw, cx + hw, 0, height, tint, 0.04)
    for i in range(4):
        for j in range(6):
            u, z = cx - hw + width * (i + 0.5) / 4, 0.3 + (height - 0.6) * j / 5
            r, top = 0.035, f.at(u, z, 0.085)
            k = [f.at(u - r, z - r, 0.04), f.at(u + r, z - r, 0.04), f.at(u + r, z + r, 0.04), f.at(u - r, z + r, 0.04)]
            for a in range(4):
                f.c.poly("paint", [k[a], k[(a + 1) % 4], top], [(0, 0)] * 3, BRASS)
    if not canopy:
        return
    f.box("wood", cx - hw - 0.4, cx + hw + 0.4, height + 0.95, height + 1.02, 0, 0.55, WALNUT, bottom=True)
    f.strip("eave", cx - hw - 0.45, cx + hw + 0.45, height + 1.02, height + 1.4, 0.02, lean=0.55)


def window(f, cx, z, width=0.8, height=1.2, canopy=True):
    hw = width / 2
    f.box("plaster", cx - hw - 0.1, cx + hw + 0.1, z - 0.12, z, 0, 0.14, WHITE)
    f.rect("paint", cx - hw, cx + hw, z, z + height, DARK, 0.015, 9)
    for i in range(5):
        u = cx - hw + width * i / 4
        f.box("paint", u - 0.018, u + 0.018, z, z + height, 0.02, 0.09, IRON)
    for j in (0.3, 0.7):
        f.box("paint", cx - hw, cx + hw, z + height * j - 0.018, z + height * j + 0.018, 0.02, 0.1, IRON)
    f.box("wood", cx - hw - 0.1, cx + hw + 0.1, z + height, z + height + 0.1, 0, 0.1, WALNUT)
    if canopy:
        f.strip("eave", cx - hw - 0.25, cx + hw + 0.25, z + height + 0.1, z + height + 0.42, 0.02, lean=0.4)


def awning(f, u0, u1, z, pattern, reach=0.75):
    """Sagging canvas on a pole, with a scalloped edge."""
    n = max(6, round((u1 - u0) / 0.3))
    rows = []
    for t in (0.0, 0.06, 0.3, 0.55, 0.8, 1.0):
        out = reach * (1 - t)
        row = []
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            sag = 0.07 * math.sin(math.pi * t) * (1 + 0.6 * math.sin(i * 1.9))
            row.append(f.at(u, z - 0.5 + 0.5 * t ** 0.85 - sag, out))
        rows.append(row)
    edge = [f.at(u0 + (u1 - u0) * i / n, z - 0.68 - 0.05 * (i % 2), reach + 0.015) for i in range(n + 1)]
    f.c.cloth(pattern, [edge] + rows, rug=False)
    f.box("wood", u0, u1, z - 0.53, z - 0.49, reach - 0.04, reach, WALNUT)
    for u in (u0 + 0.05, u1 - 0.05):
        f.c.poly("paint", [f.at(u, z - 0.95, 0.02), f.at(u, z - 0.91, 0.02), f.at(u, z - 0.49, reach - 0.02), f.at(u, z - 0.53, reach - 0.02)], [(0, 0)] * 4, IRON)
        f.c.poly("paint", [f.at(u, z - 0.95, 0.02), f.at(u, z - 0.91, 0.02), f.at(u, z - 0.49, reach - 0.02), f.at(u, z - 0.53, reach - 0.02)][::-1], [(0, 0)] * 4, IRON)


TRADES = ("textile", "copper", "leather", "spices", "pottery", "veg", "cafe")
DADOS = ["b9b2a6", "a9a59c", "c7a878", "b8b0a0", "9fa8a6", "cfae83"]
GOODS = ["c8452e", "e0a02a", "2f6f8f", "7a2f5a", "d8c9a4", "3f7d5a", "b8562c", "e6b85c"]


def shop(f, u0, u1, rng, height=2.7, kind="mixed", awned=True):
    """Open shop front. The caller must cut the matching hole in the wall."""
    d = 1.1
    c = f.c
    c.patch("plaster", f.at(u0, 0, -d), f.u * (u1 - u0), Z * height, CLAY)
    c.patch("plaster", f.at(u0, 0, 0), -f.n * d, Z * height, CLAY)
    c.patch("plaster", f.at(u1, 0, -d), f.n * d, Z * height, CLAY)
    c.patch("wood", f.at(u0, height, -d), f.n * d, f.u * (u1 - u0), WALNUT)
    f.box("wood", u0, u1, 0, 0.75, -0.55, 0.04, CEDAR)
    w = u1 - u0
    n = max(2, int(w / 0.5))
    sets = {"spice": (["antique_ceramic_vase_01", "ceramic_pot", "wooden_bowl_02"], ["wooden_bowl_02", "wicker_basket_02"]),
            "brass": (["brass_vase_02", "brass_pot_01", "brass_pot_02", "brass_vase_04"], ["brass_pot_02", "brass_pan_01", "brass_pot_01"]),
            "mixed": (["antique_ceramic_vase_01", "brass_vase_02", "wicker_basket_02", "ceramic_pot"], ["wicker_basket_02", "wicker_basket_02", "wooden_bowl_02"])}
    high, low = sets.get(kind, sets["mixed"])
    for shelf in range(3):
        z = 1.05 + shelf * 0.55
        f.box("wood", u0, u1, z - 0.04, z, -d, -d + 0.34, WALNUT)
        for i in range(n):
            u = u0 + w * (i + 0.5) / n + rng.uniform(-0.04, 0.04)
            name = rng.choice(high)
            size = LIBRARY.size(name)
            c.thing(name, f.at(u, z, -d + 0.18), rng.uniform(0, 360), min(0.46 / size.z, 0.42 / max(size.x, size.y)))
    for i in range(n):
        u = u0 + w * (i + 0.5) / n
        name = low[i % len(low)]
        size = LIBRARY.size(name)
        scale = 0.42 / max(size.x, size.y)
        at = f.at(u, 0.75, -0.24)
        c.thing(name, at, rng.uniform(0, 360), scale)
        if kind == "spice":
            cylinder(c, at + Z * size.z * scale * 0.7, 0.16, 0.0, 0.2, GOODS[(i * 3) % 8], 12)
        elif name.startswith("wicker") and "brass" not in kind:
            fruit = rng.choice(["lemon", "food_pomegranate_01"])
            for k in range(5):
                a = k * 2.4
                c.thing(fruit, at + Vector((math.cos(a) * 0.09, math.sin(a) * 0.09, size.z * scale * 0.6)), k * 70, 1.1)
    for side, u in ((-1, u0), (1, u1)):
        a, b = (u - 0.55, u - 0.02) if side < 0 else (u + 0.02, u + 0.55)
        f.box("wood", a, b, 0.05, height - 0.1, 0.01, 0.07, rng.choice([TEAL, BURGUNDY, CEDAR]))
    if awned:
        awning(f, u0 - 0.35, u1 + 0.35, height + 0.45, rng.randrange(4))


def pent_roof(f, u0, u1, rng, z=3.2, reach=0.95):
    """The wooden roof that runs along the shops of a souk, one long eave from house to house."""
    c, w, rise = f.c, u1 - u0, 0.75
    fall = f.n * reach - Z * rise
    n = max(1, round(w / 2.4))
    for i in range(n):
        # Each carpenter built his own length: small steps in height, colour and reach.
        a, b = u0 + w * i / n, u0 + w * (i + 1) / n
        dz, tint = rng.uniform(-0.07, 0.07), rng.choice([WALNUT, "7a4a2c", "93613c", "6b4a35"])
        top = f.at(a, z + rise + dz)
        c.patch("wood", top + fall, f.u * (b - a), -fall, "9a7a5c", 9)
        c.patch("wood", top - Z * 0.05, f.u * (b - a), fall, tint, 9)
        f.box("wood", a, b, z + dz - 0.24, z + dz + 0.02, reach - 0.03, reach + 0.03, tint, bottom=True)
        c.patch("wood", f.at(b, z + dz - 0.24, reach - 0.03), -f.u * (b - a), Z * 0.26, tint, 9)
        # A row of small turned drops under the front board.
        drops = max(3, round((b - a) / 0.2))
        for k in range(drops):
            u = a + (b - a) * (k + 0.5) / drops
            f.box("wood", u - 0.045, u + 0.045, z + dz - 0.33, z + dz - 0.24, reach - 0.02, reach + 0.02, "a8713f")
        for u in (a + 0.12, (a + b) / 2):
            p, q = f.at(u, z - 0.62 + dz, 0.03), f.at(u, z + dz - 0.04, reach - 0.1)
            for side, way in ((0.045, 1), (-0.045, -1)):
                low, high = p + f.u * side, q + f.u * side
                pts = [low, high, high + Z * 0.1, low + Z * 0.1]
                c.poly("wood", pts if way < 0 else pts[::-1], [(0, 0), (0.7, 0), (0.7, 0.06), (0, 0.06)], CEDAR)
            c.poly("wood", [p - f.u * 0.045, q - f.u * 0.045, q + f.u * 0.045, p + f.u * 0.045][::-1], [(0, 0), (0.7, 0), (0.7, 0.05), (0, 0.05)], CEDAR)


def hanging_cloths(f, u0, u1, rng, z=2.92, out=0.86):
    """Blankets, scarves and small rugs hung from the edge of a roof."""
    u = u0
    while u < u1 - 0.5:
        w, h = rng.uniform(0.45, 0.85), rng.uniform(0.75, 1.25)
        phase = rng.uniform(0, 6)
        rows = [[f.at(u + w * k / 5, z - h + h * j / 4, out + (1 - j / 4) * 0.05 * math.sin(k * 1.9 + phase)) for k in range(6)] for j in range(5)]
        f.c.cloth(rng.randrange(4), rows, rng.choice(["ffffff", "ffffff", "cfe0ff", "ffe3c4", "d9ffe2"]))
        u += w + rng.uniform(0.05, 0.5)


def wall_lantern(f, u, z=4.7):
    """Wrought iron arm with a lantern."""
    f.box("paint", u - 0.02, u + 0.02, z, z + 0.04, 0, 0.72, IRON, bottom=True)
    p, q = f.at(u, z - 0.45, 0.02), f.at(u, z, 0.55)
    for way in (0.02, -0.02):
        pts = [p + f.u * way, q + f.u * way, q + f.u * way + Z * 0.04, p + f.u * way + Z * 0.04]
        f.c.poly("paint", pts if way < 0 else pts[::-1], [(0, 0)] * 4, IRON)
    lantern(f.c, f.at(u, z, 0.68), 0.95)


def portal(f, cx, height=6.3):
    """The doorway of an old caravanserai: zellige at body height, carved plaster above, a carved cedar door."""
    hw, out = 2.3, 0.22
    a = Arch(cx, 1.12, 2.35, 1.34)
    ring = a.grown(0.24)
    f.box("plaster", cx - hw - 0.02, cx - hw, 0, height, 0, out, CREAM)
    f.box("plaster", cx + hw, cx + hw + 0.02, 0, height, 0, out, CREAM)
    f.wall("arabesque", cx - hw, cx + hw, 0.22, 1.62, "ffffff", [a], out)
    f.box("brick", cx - hw - 0.06, cx - 1.12, 0, 0.22, 0, out + 0.1, WHITE)
    f.box("brick", cx + 1.12, cx + hw + 0.06, 0, 0.22, 0, out + 0.1, WHITE)
    for s in (-1, 1):
        l, r = sorted((cx + s * 1.12, cx + s * hw))
        f.box("paint", l, r, 1.62, 1.70, 0.1, out + 0.03, "24346e")
    f.wall("carved", cx - hw, cx + hw, 1.70, height - 0.95, "efe6d2", [ring], out, 1.2)
    f.ring(a, 0, 0.24, out + 0.05, "carved", "fff8e6")
    for s in (-1, 1):
        # Slim side columns.
        l, r = sorted((cx + s * (hw - 0.02), cx + s * (hw - 0.24)))
        f.box("carved", l, r, 1.70, height - 0.95, out, out + 0.08, "e2d6bd")
    f.strip("corbel", cx - hw, cx + hw, height - 0.95, height - 0.35, out + 0.05)
    f.reveal(a, 0.75, "carved", "e6dcc6", out=out + 0.05)
    f.wall("carved", cx - 1.36, cx + 1.36, 0, a.top, "a4672f", out=-0.5, step=1.2)
    for u in (cx - 0.02, cx - 0.72, cx + 0.68):
        f.box("wood", u, u + 0.04, 0, a.top, -0.5, -0.45, WALNUT)
    for s in (-1, 1):
        cylinder(f.c, f.at(cx + s * 0.2, 1.15, -0.44), 0.07, 0.05, 0.05, BRASS, 10)
    f.box("wood", cx - hw - 0.3, cx + hw + 0.3, height - 0.35, height - 0.2, 0, 0.8, WALNUT, bottom=True)
    n = 14
    for i in range(n):
        u = cx - hw - 0.2 + (2 * hw + 0.4) * i / (n - 1)
        f.box("wood", u - 0.05, u + 0.05, height - 0.55, height - 0.35, 0.05, 0.7, CEDAR, bottom=True)
    f.strip("eave", cx - hw - 0.35, cx + hw + 0.35, height - 0.2, height + 0.35, 0.02, lean=0.85)
    return a


def rugs(f, u0, u1, rng, top=4.2):
    f.box("wood", u0, u1, top, top + 0.06, 0.02, 0.14, WALNUT)
    count = max(1, int((u1 - u0) / 1.35))
    order = rng.sample(range(4), 4)
    for i in range(count):
        a = u0 + (u1 - u0) * (i + 0.05) / count
        b = u0 + (u1 - u0) * (i + 0.95) / count
        low, phase = top - (b - a) * rng.uniform(1.85, 2.2), rng.uniform(0, 6)
        rows = []
        for j in range(7):
            t = j / 6
            rows.append([f.at(a + (b - a) * k / 6, low + (top + 0.05 - low) * t, 0.13 + (1 - t) * (0.05 + 0.035 * math.sin(k * 1.7 + phase))) for k in range(7)])
        f.c.cloth(order[i % 4], rows)


def blind_arch(f, cx, jamb, spring, radius):
    a = Arch(cx, jamb, spring, radius)
    f.ring(a, 0, 0.35, 0.06, "brick", CREAM)
    f.reveal(a, 0.55, "plaster", SAND)
    f.wall("wood", cx - radius, cx + radius, 0, a.top, BURGUNDY, out=-0.5)
    return a


def alley(f, cx, rng, deep=8.0, half=0.95):
    """A side street seen through its arch: dark at first, then open to the sky, with a door at the end."""
    c, a = f.c, Arch(cx, half, 2.2, half + 0.13)
    f.ring(a, 0, 0.3, 0.06, "brick", CREAM)
    f.reveal(a, 0.45, "plaster", SAND)
    tint, u0, u1 = rng.choice([CREAM, OCHRE, PINK]), cx - half - 0.13, cx + half + 0.13
    c.patch("paving", f.at(u0, 0.006, -deep), f.n * deep, f.u * (u1 - u0), STONE_GREY)
    c.patch("plaster", f.at(u0, 0, 0), -f.n * deep, Z * 6.4, tint)
    c.patch("plaster", f.at(u1, 0, -deep), f.n * deep, Z * 6.4, tint)
    c.patch("wood", f.at(u0, a.top + 0.05, -3.0), f.u * (u1 - u0), f.n * 3.0, WALNUT)
    for k in range(5):
        f.box("wood", u0, u1, a.top - 0.08, a.top + 0.05, -0.5 - k * 0.6, -0.38 - k * 0.6, CEDAR, bottom=True)
    end = Frame(c, f.at(u0, 0, -deep), f.u)
    end.wall("plaster", 0, u1 - u0, 0, 6.4, tint)
    studded_door(end, (u1 - u0) / 2, 1.0, 2.1, rng.choice([TEAL, BURGUNDY, CEDAR]), canopy=False)
    window(end, (u1 - u0) / 2, 3.9, 0.6, 0.9, canopy=False)
    plant(c, f.at(u1 - 0.35, 0, -deep + 0.8), 0.8)
    lantern(c, f.at(cx, a.top - 0.05, -2.2), 0.8)
    return a


def ground(c, x0, x1, y0, y1, tint):
    c.patch("paving", Vector((x0, y0, 0)), X * (x1 - x0), Y * (y1 - y0), tint, 1.5,
            lambda s, t: ((x0 + s * (x1 - x0)) / TILE["paving"], (y0 + t * (y1 - y0)) / TILE["paving"]))


def lane_lines(c):
    """Pale stone courses between the lanes, so the player can always read them."""
    for x in (-LINE, LINE):
        c.patch("paving", Vector((x - 0.05, 0, 0.012)), X * 0.10, Y * 30, STONE_LINE, 3)


def shade_roof(c, y0, y1, z=5.3):
    for y in (y0, (y0 + y1) / 2, y1):
        Frame(c, (-STREET_X, y, 0), X).box("wood", 0, 2 * STREET_X, z - 0.18, z, 0, 0.14, WALNUT, bottom=True)
    y = y0
    while y < y1:
        Frame(c, (-STREET_X, y, 0), X).box("wood", 0, 2 * STREET_X, z, z + 0.03, 0, 0.13, CEDAR, bottom=True)
        y += 0.42


def street_shade(c, y0, y1, rng, z=5.0):
    """Strips of cloth stretched from house to house against the sun, with light between them."""
    y, h = y0, STREET_X
    while y < y1 - 0.8:
        w, dip, lift = rng.uniform(0.9, 1.9), rng.uniform(0.18, 0.42), rng.uniform(-0.25, 0.25)
        skew = rng.uniform(-0.4, 0.4)
        rows = [[Vector((-h + 2 * h * k / 8, y + w * j / 3 + skew * k / 8, z + lift * (k / 8 - 0.5) - dip * 4 * (k / 8) * (1 - k / 8) + 0.03 * math.sin(k * 2.1 + j))) for k in range(9)] for j in range(4)]
        tint = rng.choice(["e9dcc0", "d9c39a", "c9784a", "b9a07a", "e6d5b4"])
        c.cloth(rng.randrange(4), rows, tint, rug=False)
        c.cloth(rng.randrange(4), [row[::-1] for row in rows], tint, rug=False)
        y += w + rng.uniform(0.35, 1.3)


def wall_clutter(f, w, height, rng, meter, z):
    """What a century of repairs leaves on a wall: cables, a meter, a drain pipe."""
    for i in range(rng.randrange(1, 4)):
        cable(f.c, f.at(0, z + 0.05 * i, 0.04), f.at(w, z + 0.05 * i + rng.uniform(-0.06, 0.06), 0.04), rng.uniform(0.02, 0.09), rng.choice([IRON, "4a4744", "8a857c"]), 0.012, 5)
    if rng.random() < 0.7:
        u = w - rng.uniform(0.25, 0.4)
        cylinder(f.c, f.at(u, 0.15, 0.08), 0.05, 0.05, height - 0.5, rng.choice(["9b8f7c", "6f7672", "b7a88c"]), 8, cap=False)
        for k in (1.3, 3.4, 5.6):
            f.box("paint", u - 0.075, u + 0.075, k, k + 0.05, 0, 0.14, "5a5650")
    if meter and rng.random() < 0.6:
        u = rng.uniform(0.35, 0.6)
        f.box("paint", u - 0.17, u + 0.17, 1.45, 1.95, 0, 0.13, "8f9490", bottom=True)
        f.box("paint", u - 0.11, u + 0.11, 1.62, 1.86, 0.13, 0.135, "2f3638")
        f.box("paint", u - 0.02, u + 0.02, 1.95, z, 0.01, 0.045, IRON)


def building(c, side, y0, y1, height, tint, rng, kind, previous=0.0, roofed=False):
    f = Frame(c, (-STREET_X, y0, 0), Y) if side < 0 else Frame(c, (STREET_X, y1, 0), -Y)
    return house(c, f, y1 - y0, height, tint, rng, kind, previous, roofed)


def house(c, f, w, height, tint, rng, kind, previous=0.0, roofed=False):
    openings, mid = [], w / 2
    dado, jetty = rng.choice(DADOS), False
    if kind in TRADES:
        hw = min(w / 2 - 0.62, 2.0)
        openings.append(Rect(mid, hw, 0, 2.7))
        souk.workshop(f, mid - hw, mid + hw, rng, kind, 2.7, not roofed)
    elif kind == "riad":
        openings.append(souk.riad(f, 0.35, w - 0.35, rng))
        height = 5.4
    elif kind == "tannery":
        openings.append(souk.tannery(f, 0.5, w - 0.5, rng))
        height = 4.6
    elif kind in ("shop", "spice", "brass"):
        hw = min(w / 2 - 0.75, 1.6)
        openings.append(Rect(mid, hw, 0, 2.7))
        shop(f, mid - hw, mid + hw, rng, kind=kind, awned=not roofed)
        if kind == "spice":
            for i in range(3):
                spice_sack(c, f.at(mid - hw + 0.35 + i * (2 * hw - 0.7) / 2, 0, 0.4), GOODS[(i * 3 + 1) % 8])
    elif kind == "arch":
        openings.append(blind_arch(f, mid, 0.85, 2.0, 1.02))
    elif kind == "alley":
        openings.append(alley(f, mid, rng))
    elif kind == "door":
        c.doors.append(f.at(mid, 0))
        studded_door(f, mid, tint=rng.choice([CEDAR, TEAL, BURGUNDY]), canopy=not roofed)
    elif kind == "portal":
        openings.append(portal(f, mid))
    elif kind == "rugs":
        rugs(f, 0.35, w - 0.35, rng, 2.95 if roofed else 4.2)
        for i, name in enumerate(rng.sample(["wooden_stool_02", "wicker_basket_02", "antique_ceramic_vase_01", "brass_pot_01", "wooden_bucket_01"], 3)):
            size = LIBRARY.size(name)
            c.thing(name, f.at(w * (0.25 + 0.25 * i), 0, 0.42), rng.uniform(0, 360), min(1.9, 0.62 / size.z))
    # Painted grey or ochre up to the shoulder, as most of the old streets are.
    f.wall("plaster", 0, w, 0, 1.25, dado if kind != "portal" else tint, openings)
    f.wall("plaster", 0, w, 1.25, height, tint, openings)
    f.box("plaster", 0, w, 1.23, 1.27, 0, 0.015, tint) if not openings else None
    high = kind not in ("portal", "riad", "tannery", "rugs") and not roofed
    if high and height > 7.5 and rng.random() < 0.5:
        jetty = True
        souk.jetty(f, 0.1, w - 0.1, 4.35, height - 0.45, tint, rng, rng.uniform(0.35, 0.55))
    elif high and height > 7.0 and rng.random() < 0.55:
        jetty = True
        souk.balcony(f, mid, 4.25, min(2.4, w - 1.2))
    if rng.random() < 0.5:
        souk.dish(c, f.at(w * rng.uniform(0.2, 0.8), height + 0.1, -0.4), rng.uniform(-0.8, 0.8))
    if kind in ("door", "arch"):
        thing = rng.choice(["wooden_crate_02", "plastic_crate_02", "wooden_stool_02", "wicker_basket_02"])
        # In a derb there is no room for anything beside the lanes.
        if STREET_X > 2.2:
            plant(c, f.at(mid + 1.35, 0, 0.35), 0.8)
            c.thing(thing, f.at(mid - 1.55, 0, 0.3), 90 + rng.uniform(-9, 9), 0.95)
        f.wall("wood", 0, w, 0, 1.05, WALNUT, [Rect(mid, 1.0 if kind == "door" else 1.25, 0, 1.05)], out=0.03)
    if kind != "portal":
        wall_clutter(f, w, height, rng, not roofed and kind in ("door", "arch", "plain"), 4.12 if roofed else 3.55)
    if height > 5.6 and kind != "portal" and not jetty:
        count = 2 if w > 4.5 else 1
        for i in range(count):
            window(f, w * (i + 1) / (count + 1), (4.25 if kind != "rugs" else 4.75) + 0.35 * roofed, 0.8, min(1.25, height - 5.4))
    if height > 8.6 and not jetty:
        window(f, w * rng.uniform(0.3, 0.7), 6.9, 0.7, 0.95, canopy=False)
    f.box("plaster", 0, w, height, height + 0.16, -3.0, 0.1, WHITE if tint != WHITE else TEAL)
    if rng.random() < 0.45:
        f.strip("eave", 0.1, w - 0.1, height - 0.42, height - 0.05, 0.02, lean=0.35)
    # Side walls, seen where a house rises above its neighbours.
    for u, out, across in ((0, -3.0, f.n * 3), (w, 0, f.n * -3)):
        c.patch("plaster", f.at(u, 4.6, out), across, Z * (height - 4.6), tint)
    return f


def street(seed, widths, kinds, shade=None, minaret_at=None, roofs=(), cloths=(), wash=()):
    rng, c = random.Random(seed), Chunk()
    ground(c, -STREET_X - 0.7, STREET_X + 0.7, 0, 30, STONE)
    lane_lines(c)
    for side in (-1, 1):
        y, previous, order = 0.0, 0.0, widths[side]
        for i, w in enumerate(order):
            height = rng.choice([6.4, 7.2, 7.8, 8.7, 9.6])
            if abs(height - previous) < 0.3:
                height += 0.7
            tint = rng.choice(WALLS)
            building(c, side, y, y + w, height, tint, rng, kinds[side][i], previous, side in roofs)
            y, previous = y + w, height
        f = Frame(c, (-STREET_X, 0, 0), Y) if side < 0 else Frame(c, (STREET_X, 30, 0), -Y)
        if side in roofs:
            pent_roof(f, 0, 30, rng)
            for u in (1.5, 9.0, 16.0, 24.0):
                hanging_cloths(f, u, u + rng.uniform(1.6, 3.4), rng)
        for u in (3.0, 14.6, 25.4):
            wall_lantern(f, u + rng.uniform(-0.5, 0.5), 4.75)
    for y, sag in ((4.5, 0.5), (13.0, 0.7), (26.5, 0.4)):
        cable(c, Vector((-STREET_X, y, 5.6)), Vector((STREET_X, y + rng.uniform(-2, 2), 5.2)), sag)
    for y in (8.8, 21.5):
        cable(c, Vector((-STREET_X, y, 5.0)), Vector((STREET_X, y, 5.0)), 0.25)
        for x in (-1.3, 1.3):
            lantern(c, Vector((x, y, 4.86)))
    if shade:
        shade_roof(c, *shade)
    for a, b in cloths:
        street_shade(c, a, b, rng)
    for y in wash:
        souk.laundry(c, y, rng.uniform(5.6, 6.2), STREET_X - 0.05, rng)
    if minaret_at:
        minaret(c, Vector(minaret_at))
    return c


def rows_of_houses(c, f, widths, kinds, rng, heights=(5.0, 6.2, 6.8, 7.6, 8.4)):
    at, previous = 0.0, 0.0
    for w, kind in zip(widths, kinds):
        height = rng.choice(heights)
        if abs(height - previous) < 0.3:
            height += 0.7
        house(c, Frame(c, f.at(at, 0), f.u), w, height, rng.choice(WALLS), rng, kind, previous)
        at, previous = at + w, height


# --- Turns ----------------------------------------------------------------------
# A turn is 30 m of path like every other chunk: 10 m straight, a quarter circle of
# 10 m, 10 m straight. street_chunk.gd uses the same numbers.
TURN_RADIUS = 20 / math.pi


def turn_path(s, x):
    """Point at `s` metres along a left turn, `x` to the right of the centre line."""
    if s <= 10:
        return Vector((x, s, 0))
    if s <= 20:
        a = (s - 10) / TURN_RADIUS
        r = TURN_RADIUS + x
        return Vector((-TURN_RADIUS + r * math.cos(a), 10 + r * math.sin(a), 0))
    return Vector((-TURN_RADIUS - (s - 20), 10 + TURN_RADIUS + x, 0))


def fountain(f, cx):
    """A public wall fountain in zellige, under a green tiled canopy."""
    hw = 1.55
    f.box("plaster", cx - hw - 0.3, cx + hw + 0.3, 0, 4.1, 0, 0.18, CREAM)
    f.rect("arabesque", cx - hw, cx + hw, 0.9, 3.5, "ffffff", 0.2, 1.5)
    f.strip("scallop", cx - hw, cx + hw, 3.5, 3.86, 0.2)
    for u in (cx - hw - 0.26, cx + hw + 0.02):
        f.strip("lattice_v", u, u + 0.24, 0.9, 3.86, 0.2, vertical=True)
    a = Arch(cx, 0.72, 1.7, 0.86)
    path = a.path(True)
    centre = f.at(cx, 1.75, 0.225)
    for (u0, z0), (u1, z1) in zip(path, path[1:]):
        z0, z1 = max(z0, 0.9), max(z1, 0.9)
        f.c.poly("paint", [centre, f.at(u1, z1, 0.225), f.at(u0, z0, 0.225)], [(0, 0)] * 3, "1f5b55")
    f.ring(a, -0.12, 0.2, 0.24, "brick", WHITE)
    f.box("brick", cx - 0.93, cx - 0.66, 0.86, 1.32, 0.18, 0.25, WHITE)
    f.box("brick", cx + 0.66, cx + 0.93, 0.86, 1.32, 0.18, 0.25, WHITE)
    f.cell("green_star", cx - 0.5, cx + 0.5, 1.3, 2.3, 0.235)
    f.box("trim", cx - hw, cx + hw, 0, 0.78, 0.18, 0.58, "7fa9c9")
    for k in range(5):
        f.cell("green_star", cx - hw + k * 0.62, cx - hw + (k + 1) * 0.62, 0.08, 0.70, 0.59)
    f.box("plaster", cx - hw - 0.05, cx + hw + 0.05, 0.78, 0.86, 0.18, 0.64, WHITE)
    f.box("paint", cx - hw + 0.14, cx + hw - 0.14, 0.84, 0.865, 0.24, 0.55, "3f7f8c")
    for u in (-0.4, 0.4):
        cylinder(f.c, f.at(cx + u, 1.22, 0.28), 0.03, 0.03, 0.1, BRASS, 8)
        f.box("paint", cx + u - 0.02, cx + u + 0.02, 1.22, 1.26, 0.2, 0.42, BRASS, bottom=True)
    f.box("wood", cx - hw - 0.5, cx + hw + 0.5, 4.1, 4.24, 0, 0.9, WALNUT, bottom=True)
    for i in range(9):
        u = cx - hw - 0.4 + i * (2 * hw + 0.8) / 8
        f.box("wood", u - 0.05, u + 0.05, 3.9, 4.1, 0.1, 0.8, CEDAR, bottom=True)
    f.strip("eave", cx - hw - 0.55, cx + hw + 0.55, 4.24, 4.85, 0.02, lean=0.9)


def corner(seed, narrow=False):
    """A left turn between houses. The right turn is its mirror image."""
    global STREET_X
    keep, STREET_X = STREET_X, DERB_X if narrow else STREET_X
    rng, c, h = random.Random(seed), Chunk(), STREET_X
    end, top = -TURN_RADIUS - 10, 10 + TURN_RADIUS
    ground(c, end, h + 0.7, 0, top + h + 0.7, STONE)
    for x in (-LINE, LINE):
        for i in range(30):
            p = [turn_path(i, x - 0.05), turn_path(i, x + 0.05), turn_path(i + 1, x + 0.05), turn_path(i + 1, x - 0.05)]
            c.poly("paving", [q + Z * 0.012 for q in p], [(q.x / 3.2, q.y / 3.2) for q in p], STONE_LINE)
    inner = top - h
    heights = (6.2, 7.0, 7.8, 8.6)
    shops = ("door", "plain") if narrow else ("door", "leather")
    rows_of_houses(c, Frame(c, (-h, 0, 0), Y), [5.0, 5.0], shops, rng, heights)
    round_house(c, TURN_RADIUS - h, rng, 6.4 if narrow else 7.2)
    rows_of_houses(c, Frame(c, (-TURN_RADIUS, inner, 0), -X), [5.0, 5.0], ["plain", "arch"] if narrow else ["shop", "portal"], rng, heights)
    rows_of_houses(c, Frame(c, (h, top + h, 0), -Y), [7.0, 6.6, top + h - 13.6], ["plain", "alley", "door"] if narrow else ["rugs", "pottery", "door"], rng, heights)
    far = Frame(c, (end, top + h, 0), X)
    wide = h - end
    rows_of_houses(c, far, [wide - 13.2, 6.6, 6.6], ["arch", "door", "plain"] if narrow else ["alley", "copper", "plain"], rng, heights)
    fountain(far, wide - 3.3)
    c.thing("moroccan_lantern", (h - 0.5, top + h - 0.5, 0), 0, 1.7, True)
    for name, x, y, s in (("antique_ceramic_vase_01", h - 0.55, top + h - 1.3, 1.5), ("wooden_bucket_01", h - 3.0, top + h - 1.25, 1.0), ("brass_pot_01", h - 1.1, top + h - 0.55, 1.4)):
        c.thing(name, (x, y, 0), rng.uniform(0, 360), s, True)
    cable(c, Vector((-h, 4, 5.4)), Vector((h, 5.5, 5.2)), 0.4)
    lantern(c, Vector((0, 4.8, 4.9)))
    if narrow:
        # Stepped walls close the wider street at both ends.
        gap = keep + 0.7 - h
        for x in (-keep - 0.7, h):
            Frame(c, (x, 0, 0), X).wall("plaster", 0, gap, 0, 7.4, SAND)
        for y in (top - h, top + keep + 0.7):
            Frame(c, (end, y, 0), -Y).wall("plaster", 0, gap, 0, 7.4, SAND)
        for y in (3.2, 8.4):
            souk.laundry(c, y, rng.uniform(5.3, 6.0), h - 0.05, rng)
    STREET_X = keep
    return c


def round_house(c, radius, rng, height, steps=10):
    """The house on the inside of a bend. Its corner was cut round long ago, so that mules
    and loads could pass: everybody keeps the same distance from it all the way."""
    tint = rng.choice([CREAM, OCHRE, PINK])
    point = lambda i: Vector((-TURN_RADIUS + radius * math.cos(i * math.pi / 2 / steps), 10 + radius * math.sin(i * math.pi / 2 / steps), 0))
    for i in range(steps):
        a, b = point(i), point(i + 1)
        w = (b - a).length
        f = Frame(c, a, (b - a).normalized())
        f.wall("plaster", 0, w, 0, height, tint)
        f.rect("arabesque", 0, w, 0.12, 1.25, "ffffff", 0.02, 9, lambda s, t, i=i: ((i + s) * w / 4.6, (0.12 + 1.13 * t) / 4.6))
        f.box("wood", 0, w, 1.25, 1.33, 0, 0.05, WALNUT)
        f.box("brick", 0, w, 0, 0.12, 0, 0.05, WHITE)
        f.strip("corbel", 0, w, height - 0.75, height - 0.25, 0.03)
        f.strip("eave", 0, w, height - 0.1, height + 0.3, 0.02, lean=0.35)
        if i in (2, 7):
            window(f, w / 2, 3.6, 0.42, 1.0, canopy=False)
        # The roof, seen from nowhere, still casts a shadow.
        c.poly("plaster", [a + Z * height, b + Z * height, Vector((-TURN_RADIUS, 10, height))], [(0, 0), (0.2, 0), (0.1, 0.2)], WHITE)
    m = steps // 2
    wall_lantern(Frame(c, point(m), (point(m + 1) - point(m)).normalized()), 0.3, 3.3)


def square(seed):
    """The street opens on a small square, like place Seffarine: coppersmiths, orange trees,
    a fountain, cafe tables. The lanes cross it straight on."""
    rng, c, wide = random.Random(seed), Chunk(), 6.0
    ground(c, -wide - 0.7, wide + 0.7, 0, 30, STONE)
    lane_lines(c)
    heights = (6.4, 7.2, 8.0, 8.8)
    for side in (-1, 1):
        for y0, y1, kind in ((0.0, 5.0, "door" if side < 0 else "plain"), (25.0, 30.0, "plain" if side < 0 else "arch")):
            building(c, side, y0, y1, rng.choice(heights), rng.choice(WALLS), rng, kind)
        gap = wide - STREET_X
        # The wall one runs towards at the end of the square, and the one behind.
        x = -wide if side < 0 else STREET_X
        house(c, Frame(c, (x, 25.0, 0), X), gap, 7.6, rng.choice(WALLS), rng, "plain")
        Frame(c, (x + gap, 5.0, 0), -X).wall("plaster", 0, gap, 0, 7.0, SAND)
        f = Frame(c, (-wide, 5, 0), Y) if side < 0 else Frame(c, (wide, 25, 0), -Y)
        kinds = ["copper", "alley", "copper"] if side < 0 else ["cafe", "plain", "copper"]
        rows_of_houses(c, f, [6.6, 6.0, 7.4], kinds, rng, heights)
        if side > 0:
            fountain(f, 9.6)
        for y in (9.0, 20.6):
            souk.orange_tree(c, Vector((side * 3.55, y, 0)), rng, 1.15)
    for x, y, t in ((4.4, 23.0, 1), (4.5, 5.9 + 11.6, 0)):
        cafe_set(c, Vector((x, y, 0)), x * 40)
    umbrella(c, Vector((4.5, 21.4, 0)), 2, 1.1)
    handcart(c, Vector((-4.4, 17.2, 0)))
    for x, y in ((-3.4, 6.3), (3.4, 6.3), (-5.2, 24.2), (5.3, 24.3)):
        plant(c, Vector((x, y, 0)), 1.0)
    for y in (3.0, 27.0):
        lantern(c, Vector((0, y, 4.9)))
        cable(c, Vector((-STREET_X, y, 5.0)), Vector((STREET_X, y, 5.0)), 0.15)
    return c


# --- Narrow streets --------------------------------------------------------------

def covered_passage(c, y0, y1, z, tint):
    """A room built over the street, carried on cedar beams."""
    h = STREET_X
    c.patch("wood", Vector((-h, y1, z)), Y * (y0 - y1), X * 2 * h, WALNUT)
    y = y0 + 0.2
    while y < y1:
        Frame(c, (-h, y, 0), X).box("wood", 0, 2 * h, z - 0.2, z, -0.09, 0.09, CEDAR, bottom=True)
        y += 0.62
    for f in (Frame(c, (-h, y0, 0), X), Frame(c, (h, y1, 0), -X)):
        f.wall("plaster", 0, 2 * h, z, z + 3.0, tint)
        f.box("wood", 0, 2 * h, z - 0.26, z + 0.06, 0, 0.14, WALNUT, bottom=True)
        window(f, h, z + 0.95, 1.0, 1.3, canopy=False)
        f.strip("eave", 0, 2 * h, z + 2.6, z + 3.0, 0.02, lean=0.35)
    lantern(c, Vector((0, (y0 + y1) / 2, z - 0.18)))


def shoring(c, y, z=4.6):
    """Timber props that hold two old walls apart, common in Talaa Kebira."""
    h = STREET_X
    for dy, tilt in ((0, 0.0), (0.7, 0.35)):
        a, b = Vector((-h, y + dy, z + tilt)), Vector((h, y + dy, z + 0.35 - tilt))
        d, r = (b - a), 0.09
        c.patch("wood", a + Vector((0, -r, -r)), d, Z * 2 * r, CEDAR)
        c.patch("wood", a + Vector((0, r, r)), d, Z * -2 * r, CEDAR)
        c.patch("wood", a + Vector((0, r, -r)), d, Y * -2 * r, WALNUT)
        c.patch("wood", a + Vector((0, -r, r)), d, Y * 2 * r, CEDAR)
    for x in (-h, h):
        f = Frame(c, (x, y - 0.5, 0), Y) if x < 0 else Frame(c, (x, y + 1.2, 0), -Y)
        f.box("wood", 0, 1.7, z - 0.45, z + 0.65, 0, 0.09, WALNUT, bottom=True)


def pinch(c, y, side):
    """An old buttress that closes one lane: the passage is only two lanes wide here."""
    h, wide = STREET_X, STREET_X - LINE - 0.03
    x0 = -h if side < 0 else h - wide
    f = Frame(c, (x0, y, 0), X)
    a = Arch(wide / 2, 0.55, 1.5, 0.62)
    f.wall("plaster", 0, wide, 0, 5.4, CREAM, [a])
    f.ring(a, 0, 0.2, 0.03, "brick", CREAM)
    f.reveal(a, 0.5, "plaster", SAND)
    f.wall("wood", 0, wide, 0, 2.2, TEAL, out=-0.45)
    face = Frame(c, (-LINE - 0.03, y, 0), Y) if side < 0 else Frame(c, (LINE + 0.03, y + 1.4, 0), -Y)
    face.wall("plaster", 0, 1.4, 0, 5.4, CREAM)
    c.patch("plaster", Vector((x0, y, 5.4)), X * wide, Y * 1.4, SAND)
    f.strip("eave", 0, wide, 5.0, 5.4, 0.02, lean=0.35)
    # Pale edge, so the player reads the closed lane early.
    f.box("plaster", (wide - 0.14) if side < 0 else 0, wide if side < 0 else 0.14, 0, 2.6, 0, 0.03, WHITE)


def derb(seed, kinds, side, cover, props):
    """A narrow residential street: tall walls close together, few shops, much shade.
    `side` closes one lane with a buttress; 0 leaves all three open."""
    global STREET_X
    keep, STREET_X = STREET_X, DERB_X
    rng, c = random.Random(seed), Chunk()
    ground(c, -STREET_X - 0.7, STREET_X + 0.7, 0, 30, STONE_GREY)
    lane_lines(c)
    widths = {-1: [6, 5.5, 6.5, 5, 7], 1: [5, 7, 5.5, 6.5, 6]}
    heights = (7.4, 8.2, 9.0, 9.8)
    rows_of_houses(c, Frame(c, (-STREET_X, 0, 0), Y), widths[-1], kinds[-1], rng, heights)
    rows_of_houses(c, Frame(c, (STREET_X, 30, 0), -Y), widths[1][::-1], kinds[1][::-1], rng, heights)
    # The narrow part starts and ends with a stepped wall that closes the wider street.
    for y, turned in ((0.0, False), (30.0, True)):
        for s in (-1, 1):
            x0 = -keep - 0.7 if s < 0 else STREET_X
            f = Frame(c, (x0, y, 0), X) if not turned else Frame(c, (x0 + keep + 0.7 - STREET_X, y, 0), -X)
            f.wall("plaster", 0, keep + 0.7 - STREET_X, 0, 7.4, SAND)
    for a, b in (cover if isinstance(cover[0], tuple) else (cover,)):
        covered_passage(c, a, b, 4.35, rng.choice([CREAM, OCHRE, PINK]))
    for y in props:
        shoring(c, y)
    if side:
        pinch(c, 20.5, side)
    for u in (4.0, 16.4, 27.0):
        wall_lantern(Frame(c, (-STREET_X, 0, 0), Y), u, 3.9)
        wall_lantern(Frame(c, (STREET_X, 30, 0), -Y), 30 - u - 1.4, 3.9)
    cable(c, Vector((-STREET_X, 17.5, 5.6)), Vector((STREET_X, 18.6, 5.8)), 0.3)
    for y in (2.6, 18.8, 28.4):
        souk.laundry(c, y, rng.uniform(5.3, 6.0), STREET_X - 0.05, rng)
    STREET_X = keep
    return c


def mirrored(c):
    m = Chunk()
    m.verts = [Vector((-v.x, v.y, v.z)) for v in c.verts]
    m.faces = [tuple(reversed(f)) for f in c.faces]
    m.uvs = [list(reversed(u)) for u in c.uvs]
    m.mats, m.tints, m.objects = c.mats, c.tints, c.objects
    m.doors = [Vector((-at.x, at.y, at.z)) for at in c.doors]
    m.spots = [[who, Vector((-at.x, at.y, at.z)), Vector((-way.x, way.y, way.z))] for who, at, way in c.spots]
    m.normals = {k: [Vector((-n.x, n.y, n.z)) for n in reversed(v)] for k, v in c.normals.items()}
    return m


def minaret(c, base):
    """Distant background only, off the player's path."""
    w, h = 3.4, 17.0
    for o, u in ((base + Vector((-w / 2, -w / 2, 0)), X), (base + Vector((w / 2, -w / 2, 0)), Y), (base + Vector((-w / 2, w / 2, 0)), -Y)):
        f = Frame(c, o, u)
        f.rect("plaster", 0, w, 0, h, SAND, 0, 3)
        f.cell("green_star", 0.5, w - 0.5, h - 9.0, h - 6.6, 0.04)
        f.cell("green_star", 0.5, w - 0.5, h - 6.6, h - 4.2, 0.04)
        f.cell("green_star", 0.5, w - 0.5, h - 4.2, h - 1.8, 0.04)
        f.strip("lattice_h", 0, w, h - 1.4, h - 0.1, 0.05, "9fd0b4")
        for i in range(5):
            f.box("plaster", w * (i + 0.2) / 5, w * (i + 0.8) / 5, h, h + 0.6, -0.4, 0.0, CREAM)
    s = 1.6
    for o, u in ((base + Vector((-s / 2, -s / 2, h)), X), (base + Vector((s / 2, -s / 2, h)), Y), (base + Vector((-s / 2, s / 2, h)), -Y)):
        f = Frame(c, o, u)
        f.rect("plaster", 0, s, 0, 3.2, SAND, 0, 3)
        f.cell("green_star", 0.2, s - 0.2, 0.9, 2.1, 0.03)
        f.strip("lattice_h", 0, s, 2.6, 3.2, 0.03, "9fd0b4")
    top = base + Z * (h + 3.2)
    cylinder(c, top, 0.75, 0.0, 0.8, GREEN, 8)
    for z, r in ((0.8, 0.2), (1.2, 0.15), (1.5, 0.1)):
        cylinder(c, top + Z * z, r, r * 0.4, r * 1.6, BRASS, 6)


# --- Chunk 1: Bab Boujloud ----------------------------------------------------

def stepped_wall(f, u0, u1, low, high, tint, rising):
    """Side walls that climb in steps towards the gate, as in the real place."""
    steps = 4
    for i in range(steps):
        a, b = u0 + (u1 - u0) * i / steps, u0 + (u1 - u0) * (i + 1) / steps
        k = i if rising else steps - 1 - i
        h = low + (high - low) * k / (steps - 1)
        f.wall("plaster", a, b, 0, h, tint)
        f.box("plaster", a, b, h, h + 0.05, -0.5, 0.02, tint)
        side = a if rising else b
        f.box("plaster", side - 0.01, side + 0.01, h - (high - low) / 3, h, -0.5, 0.0, tint)


def road_sign(c, base, two_bars=False):
    cylinder(c, base, 0.035, 0.035, 2.9, "8d9296", 6)
    f = Frame(c, base + Z * 2.7 - Y * 0.05, X)
    for r, out, tint in ((0.36, 0.0, "b8242a"), (0.29, 0.01, "27509a")):
        pts = [f.at(r * math.cos(i * math.pi / 8), r * math.sin(i * math.pi / 8), out) for i in range(16)]
        c.poly("paint", pts, [(0, 0)] * 16, tint)
    a, b = Vector((0.707, 0, -0.707)) * 0.3, Vector((0.707, 0, 0.707)) * 0.04
    o = f.at(0, 0, 0.02)
    c.poly("paint", [o - a - b, o + a - b, o + a + b, o - a + b], [(0, 0)] * 4, "b8242a")


def market_stall(c, x, y, rng, kind):
    """A stand of the market in front of the gate, right beside the lanes."""
    f = Frame(c, (x, y, 0), Y) if x < 0 else Frame(c, (x, y + 2.6, 0), -Y)
    if kind == "clothes":
        for u in (0.15, 1.3, 2.45):
            souk.garments(f, u, 2.35, rng, 0.9)
        f.box("wood", 0.1, 2.5, 0, 0.7, 0.05, 0.75, CEDAR)
        for i in range(8):
            for k in range(rng.randrange(1, 4)):
                f.box("cloth_plain", 0.16 + i * 0.29, 0.4 + i * 0.29, 0.7 + k * 0.08, 0.77 + k * 0.08, 0.12, 0.68, rng.choice(souk.CLOTHES))
    elif kind == "spices":
        order = rng.sample(souk.SPICES, 8)
        for i in range(4):
            souk.drum(f, 0.35 + i * 0.62, 0.7, 0.27, 0.45, order[i])
            souk.drum(f, 0.35 + i * 0.62, 0.1, 0.27, 0.85, order[i + 4])
    else:
        names = rng.sample(["tomatoes", "greens", "oranges"], 3)
        for i in range(3):
            souk.tray(f, 0.05 + i * 0.85, 0.85 + i * 0.85, 0.55, 0.95, 0.05, 0.75, names[i], rng)
        f.box("wood", 0.05, 2.6, 0, 0.42, 0.05, 0.6, CEDAR)
    for u in (0.02, 2.58):
        for out in (0.0, 0.9):
            f.box("wood", u - 0.03, u + 0.03, 0, 2.75 - out * 0.35, out - 0.03, out + 0.03, WALNUT)
    souk.canvas(f, -0.1, 2.7, 2.95, rng.choice(["c8606a", "a8323a", "d9808a", "3f7d6a", "c9a25a"]), rng, 1.05)


def handcart(c, o):
    """A wooden porter's cart, loaded."""
    f = Frame(c, o, X)
    f.box("wood", -0.6, 0.6, 0.55, 0.63, 0, 2.0, CEDAR, bottom=True)
    for u in (-0.6, 0.55):
        f.box("wood", u, u + 0.05, 0.63, 0.86, 0, 2.0, WALNUT, bottom=True)
        f.box("wood", u, u + 0.05, 0.60, 0.66, -1.1, 0.0, WALNUT, bottom=True)
    for u in (-0.70, 0.70):
        n = 20
        for r0, r1, tint in ((0.42, 0.35, IRON), (0.35, 0.30, CEDAR), (0.09, 0.0, WALNUT)):
            for i in range(n):
                p = [o + Vector((u, -1.0 + r * math.cos(k * 2 * math.pi / n), 0.42 + r * math.sin(k * 2 * math.pi / n))) for r, k in ((r0, i), (r0, i + 1), (r1, i + 1), (r1, i))]
                c.poly("paint", p, [(0, 0)] * 4, tint)
                c.poly("paint", p[::-1], [(0, 0)] * 4, tint)
        for i in range(8):
            a = i * math.pi / 4
            d, e = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a))) * 0.02
            q = [o + Vector((u, -1.0, 0.42)) + k for k in (d * 0.06 - e, d * 0.32 - e, d * 0.32 + e, d * 0.06 + e)]
            c.poly("paint", q, [(0, 0)] * 4, CEDAR)
            c.poly("paint", q[::-1], [(0, 0)] * 4, CEDAR)
    c.thing("wooden_crate_02", o + Vector((-0.22, -0.65, 0.63)), 0, 1.0, True)
    c.thing("cement_bag", o + Vector((0.25, -1.45, 0.63)), 4, 1.0, True)
    c.thing("cement_bag", o + Vector((0.22, -1.4, 0.80)), -6, 1.0, True)
    c.thing("cardboard_box_01", o + Vector((-0.2, -1.55, 0.63)), 8, 0.95, True)


def bab_boujloud():
    rng, c = random.Random(7), Chunk()
    gate_y, depth, half = 22.0, 2.6, 9.6
    ground(c, -13.7, 13.7, 0, gate_y + 0.8, STONE_GREY)
    ground(c, -STREET_X - 0.7, STREET_X + 0.7, gate_y + 0.8, 30, STONE)
    lane_lines(c)

    # The gate. Real proportions, but the main arch is widened to fit three lanes.
    f = Frame(c, (0, gate_y, 0), X)
    main = Arch(0, 2.5, 2.9, 2.95)
    sides = [Arch(s * 6.72, 0.8, 3.3, 1.0) for s in (-1, 1)]
    holes = [main] + sides
    f.wall("plaster", -half, half, 0, 12.7, OCHRE, holes, step=1.6)
    f.wall("wood", -half, half, 0, 1.9, CEDAR, holes, out=0.05, step=1.2)
    f.wall("arabesque", -7.95, 7.95, 3.45, 9.9, "ffffff",
           [main.grown(0.95)] + [a.grown(0.32) for a in sides], out=0.03, step=1.8)
    for u0, u1, z0, z1 in ((-8.02, 8.02, 9.9, 9.97), (-8.02, -7.95, 3.45, 9.9), (7.95, 8.02, 3.45, 9.9)):
        f.box("paint", u0, u1, z0, z1, 0, 0.06, "24346e")
    f.strip("lattice_h", -8.95, 8.95, 10.45, 11.1, 0.04)
    for s in (-1, 1):
        a, b = sorted((s * 8.33, s * 8.95))
        f.strip("lattice_v", a, b, 4.9, 10.45, 0.04, vertical=True)
        f.cell("blue_star", a, b, 3.5, 4.9, 0.045)
        f.box("plaster", *sorted((s * 9.15, s * half)), 0, 12.3, 0, 0.22, OCHRE, step=2)
        f.cell("window", *sorted((s * 5.65, s * 7.35)), 6.35, 9.2, 0.05)
    f.strip("corbel", -9.15, 9.15, 11.3, 12.3, 0.05)
    f.strip("eave", -half - 0.15, half + 0.15, 12.45, 12.8, 0.02, "b8e0c4", lean=0.42)
    f.box("plaster", -half, half, 12.7, 13.0, -depth, 0.0, OCHRE, step=2)
    count = 18
    for i in range(count):
        u = -half + 0.32 + (2 * half - 0.64) * i / (count - 1)
        f.box("plaster", u - 0.31, u + 0.31, 13.0, 13.85, -0.55, 0.0, SAND)
        peak = f.at(u, 14.12, -0.27)
        k = [f.at(u - 0.36, 13.85, 0.05), f.at(u + 0.36, 13.85, 0.05), f.at(u + 0.36, 13.85, -0.6), f.at(u - 0.36, 13.85, -0.6)]
        for a in range(4):
            c.poly("plaster", [k[a], k[(a + 1) % 4], peak], [(0, 0), (0.2, 0), (0.1, 0.1)], SAND)

    # Arches: brick band, scalloped tile trim, rosette, passage and doors.
    f.ring(main, 0, 0.75, 0.08, "brick", CREAM)
    f.ring(main, 0.72, 1.12, 0.07, "trim", "ffffff", "scallop")
    f.cell("rosette", -0.42, 0.42, main.top + 1.0, main.top + 1.84, 0.09)
    f.reveal(main, depth, "brick", OCHRE, out=0.08)
    for a in sides:
        f.ring(a, 0, 0.3, 0.08, "brick", CREAM)
        f.ring(a, 0.28, 0.5, 0.07, "trim", "ffffff", "scallop")
        f.cell("rosette", a.cx - 0.24, a.cx + 0.24, a.top + 0.42, a.top + 0.9, 0.09)
        f.reveal(a, 0.7, "brick", OCHRE, out=0.08)
        f.wall("wood", a.cx - 1.05, a.cx + 1.05, 0, a.top, BURGUNDY, out=-0.6)
        f.box("paint", a.cx - 0.02, a.cx + 0.02, 0, a.top - 0.1, -0.6, -0.56, DARK)
    for s in (-1, 1):
        # Open door leaves, folded back against the passage. They stay outside the lanes.
        leaf = Frame(c, (s * 2.47, gate_y + (0.3 if s < 0 else 2.4), 0), Y if s < 0 else -Y)
        leaf.wall("wood", 0, 2.1, 0, 5.4, BURGUNDY)
        f.box("plaster", *sorted((s * 2.5, s * 3.55)), 2.45, 2.75, 0, 0.16, CREAM, bottom=True)

    # Walls either side of the gate, and around the square.
    left = Frame(c, (-13, gate_y + 0.5, 0), X)
    stepped_wall(left, 0, 13 - half, 5.2, 8.0, PINK, True)
    left.wall("wood", 0, 13 - half, 0, 1.7, CEDAR, out=0.04)
    right = Frame(c, (half, gate_y + 0.5, 0), X)
    stepped_wall(right, 0, 13 - half, 5.2, 8.0, CREAM, False)
    right.wall("wood", 0, 13 - half, 0, 1.7, CEDAR, out=0.04)
    window(right, 1.9, 2.9, 0.7, 1.1, canopy=False)

    wl = Frame(c, (-13, 0, 0), Y)
    arches = [blind_arch(wl, u, 1.5, 2.2, 1.75) for u in (17.6, 11.2)]
    wl.wall("plaster", 0, gate_y + 0.5, 0, 5.2, PINK, arches)
    wl.box("plaster", 0, gate_y + 0.5, 5.2, 5.4, -0.6, 0.08, SAND, step=3)
    window(wl, 14.4, 2.6)
    wr = Frame(c, (13, gate_y + 0.5, 0), -Y)
    hole = Rect(9.5, 1.7, 0, 2.7)
    wr.wall("plaster", 0, gate_y + 0.5, 0, 6.0, CREAM, [hole])
    shop(wr, 7.8, 11.2, rng)
    studded_door(wr, 4.0, tint=TEAL)
    wr.box("plaster", 0, gate_y + 0.5, 6.0, 6.2, -0.6, 0.08, WHITE, step=3)
    window(wr, 6.4, 3.9)
    window(wr, 12.9, 3.9)

    # Square furniture, all outside the lanes.
    for side in (-1, 1):
        for i, y in enumerate((-0.2, 3.0, 6.3, 9.5, 12.8, 16.0, 19.0)):
            market_stall(c, side * 3.25, y, rng, ("food", "clothes", "spices")[(i + (side > 0)) % 3])
    road_sign(c, Vector((-6.2, 14.5, 0)))
    road_sign(c, Vector((-8.4, 18.0, 0)))
    handcart(c, Vector((-8.6, 13.6, 0)))
    for x, y, t in ((8.4, 14.5, 1), (10.4, 17.8, 0), (-10.6, 8.0, 2)):
        umbrella(c, Vector((x, y, 0)), t)
        cafe_set(c, Vector((x + 0.3, y - 0.25, 0)), x * 40)
    for x, y in ((9.0, 21.4), (11.4, 21.6), (-11.8, 21.6), (5.6, 21.3), (-5.6, 21.3)):
        plant(c, Vector((x, y, 0)), 1.0)
    cable(c, Vector((-13, 15, 5.2)), Vector((-9.6, 22.2, 7.6)), 0.4)
    cable(c, Vector((13, 14, 6.0)), Vector((9.6, 22.2, 7.0)), 0.4)

    # First houses inside the gate: the white cafe with its gallery, and a shop.
    y0 = gate_y + depth
    cafe = building(c, -1, y0, 30, 9.6, WHITE, rng, "cafe")
    cafe.box("wood", 0, 30 - y0, 4.0, 4.12, 0, 0.6, WALNUT, bottom=True)
    cafe.strip("eave", 0, 30 - y0, 6.5, 6.9, 0.02, lean=0.5)
    for i in range(3):
        u = 0.95 + i * 1.75
        a = Arch(u, 0.5, 8.2, 0.6, z0=7.2)
        path = a.path()
        c.poly("paint", [cafe.at(p, z, 0.02) for p, z in path[::-1]], [(0, 0)] * len(path), DARK)
        cafe.box("paint", u - 0.6, u + 0.6, 7.2, 7.26, 0, 0.18, TEAL)
        for k in range(6):
            cafe.box("paint", u - 0.55 + k * 0.2, u - 0.52 + k * 0.2, 7.2, 7.75, 0.1, 0.13, WHITE)
        cafe.box("paint", u - 0.6, u + 0.6, 7.75, 7.8, 0.08, 0.15, WHITE)
    building(c, 1, y0, 30, 5.6, OCHRE, rng, "textile")
    for x in (-1.6, 1.6):
        lantern(c, Vector((x, 27.5, 4.9)))
    cable(c, Vector((-STREET_X, 27.5, 5.05)), Vector((STREET_X, 27.5, 5.05)), 0.2)
    return c


# --- Baking and export --------------------------------------------------------

def bake_soft_shadow(c, rays=20, reach=4.5):
    """Darkens corners: from each vertex, counts how many directions are blocked."""
    tree = BVHTree.FromPolygons(c.verts, c.faces)
    rng, dirs = random.Random(1), []
    for i in range(rays):
        r, a = math.sqrt((i + 0.5) / rays), i * 2.39996
        dirs.append((r * math.cos(a), r * math.sin(a), math.sqrt(1 - r * r)))
    cache, colours = {}, []
    shade = {}
    for index, (face, tint) in enumerate(zip(c.faces, c.tints)):
        p = [c.verts[i] for i in face]
        if index in c.objects:
            # Scanned objects: one shade for the whole object, darker where it touches the ground.
            first = c.objects[index]
            if first not in shade:
                mine = [v for k, o in c.objects.items() if o == first for v in (c.verts[i] for i in c.faces[k])]
                low, high = min(v.z for v in mine), max(v.z for v in mine)
                start = sum(mine, Vector()) / len(mine)
                start.z = high + 0.02
                blocked = sum(1 - d / reach for d in (tree.ray_cast(start, Vector(k), reach)[3] for k in dirs) if d is not None)
                shade[first] = (1.0 - 0.6 * (blocked / rays) ** 0.85, low)
            light, low = shade[first]
            colours.append([tuple(k * light * min(1.0, 0.62 + 2.2 * (v.z - low)) for k in tint) + (1.0,) for v in p])
            continue
        n = (p[1] - p[0]).cross(p[2] - p[0]).normalized()
        t = n.orthogonal().normalized()
        b = n.cross(t)
        middle = sum(p, Vector()) / len(p)
        out = []
        for v in p:
            key = (round(v.x, 2), round(v.y, 2), round(v.z, 2), round(n.x, 1), round(n.y, 1), round(n.z, 1))
            if key not in cache:
                start = v.lerp(middle, 0.04) + n * 0.03
                hit = 0.0
                for x, y, z in dirs:
                    d = tree.ray_cast(start, t * x + b * y + n * z, reach)[3]
                    if d is not None:
                        hit += 1 - d / reach
                cache[key] = 1.0 - 0.72 * (hit / rays) ** 0.85
            out.append(tuple(k * cache[key] for k in tint) + (1.0,))
        colours.append(out)
    return colours


def export(name, c, folder=None):
    colours = bake_soft_shadow(c)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(c.verts, [], c.faces)
    names = sorted(set(c.mats))
    for m in names:
        mesh.materials.append(bpy.data.materials.new(m))
    uv = mesh.uv_layers.new(name="UVMap")
    # Second set, in metres / 9: the weather texture runs over whole walls, not per piece.
    wide = mesh.uv_layers.new(name="Weather")
    col = mesh.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    for poly, mat, uvs, cols in zip(mesh.polygons, c.mats, c.uvs, colours):
        poly.material_index = names.index(mat)
        poly.use_smooth = poly.index in c.normals
        for k, loop in enumerate(poly.loop_indices):
            uv.data[loop].uv = uvs[k]
            v, n = mesh.vertices[mesh.loops[loop].vertex_index].co, poly.normal
            across = Z.cross(n)
            wide.data[loop].uv = (v.dot(across.normalized()) / 9, v.z / 9) if across.length > 0.7 else (v.x / 9, v.y / 9)
            if mat == "plaster" and v.z < 0.7 and across.length > 0.7:
                cols[k] = tuple(a * b for a, b in zip(cols[k], (0.74, 0.70, 0.64, 1.0)))
            col.data[loop].color = cols[k]
    mesh.color_attributes.active_color = col
    mesh.update()
    corners = []
    for poly in mesh.polygons:
        corners += c.normals.get(poly.index) or [poly.normal.copy()] * poly.loop_total
    mesh.normals_split_custom_set(corners)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.export_scene.gltf(filepath=str((folder or OUT) / f"{name}.glb"), export_format="GLB", export_yup=True,
                              export_vertex_color="ACTIVE", export_materials="EXPORT")
    print(f"BUILT {name}: {sum(len(f) - 2 for f in c.faces)} triangles, {len(names)} materials")


CHUNKS = {
    "bab_boujloud": bab_boujloud,
    # Talaa Kebira: clothes hung on both sides until only the middle of the street is left.
    "souk_textile": lambda: street(
        11, {-1: [6.0, 5.5, 6.5, 6.0, 6.0], 1: [5.5, 6.5, 5.5, 6.5, 6.0]},
        {-1: ["textile", "textile", "rugs", "textile", "leather"], 1: ["textile", "rugs", "textile", "textile", "textile"]},
        minaret_at=(-10.5, 25.0, 0), roofs=(1,), cloths=((2.0, 9.0), (17.0, 27.0))),
    # Seffarine and the leather souk: hammers, trays and satchels, under a wooden roof.
    "souk_copper": lambda: street(
        17, {-1: [5.0, 6.0, 6.0, 7.0, 6.0], 1: [6.5, 5.5, 6.0, 5.5, 6.5]},
        {-1: ["copper", "leather", "copper", "alley", "leather"], 1: ["leather", "copper", "alley", "copper", "leather"]},
        shade=(9.0, 20.0), wash=(4.5, 24.5)),
    "souk_spice": lambda: street(
        23, {-1: [5.5, 6.5, 5.5, 6.5, 6.0], 1: [6.5, 5.5, 6.0, 5.5, 6.5]},
        {-1: ["spices", "pottery", "spices", "pottery", "alley"], 1: ["pottery", "spices", "alley", "spices", "pottery"]}, roofs=(-1,), cloths=((12.0, 22.0),)),
    "souk_food": lambda: street(
        37, {-1: [6.5, 5.5, 6.0, 6.0, 6.0], 1: [5.5, 6.5, 6.0, 6.5, 5.5]},
        {-1: ["veg", "cafe", "veg", "spices", "veg"], 1: ["cafe", "veg", "veg", "alley", "cafe"]}, cloths=((8.0, 13.0),), wash=(16.5, 22.5, 27.0)),
    # What the walls hide: a school front, a courtyard, the dye pits.
    "souk_hidden": lambda: street(
        43, {-1: [5.0, 9.0, 5.0, 5.5, 5.5], 1: [7.0, 5.0, 5.5, 8.5, 4.0]},
        {-1: ["door", "riad", "leather", "arch", "copper"], 1: ["portal", "arch", "leather", "tannery", "plain"]}, wash=(17.0,)),
    "turn_left": lambda: corner(31),
    "turn_right": lambda: mirrored(corner(31)),
    "derb_left": lambda: corner(67, True),
    "derb_right": lambda: mirrored(corner(67, True)),
    "square": lambda: square(71),
    "derb_a": lambda: derb(41, {-1: ["door", "plain", "arch", "copper", "plain"], 1: ["plain", "door", "plain", "arch", "door"]}, -1, (7.5, 14.0), (16.6, 25.5)),
    "derb_b": lambda: derb(57, {-1: ["arch", "door", "cafe", "plain", "door"], 1: ["pottery", "plain", "door", "plain", "arch"]}, 1, (9.0, 17.5), (4.0, 26.0)),
    # The dark one: rooms built over the street, light only between them, side streets left and right.
    "derb_c": lambda: derb(83, {-1: ["plain", "alley", "door", "arch", "alley"], 1: ["door", "plain", "alley", "door", "plain"]}, 0, ((3.0, 11.0), (14.5, 23.5)), (1.4, 26.2)),
}

souk.B = sys.modules[__name__]
STEP = 0.5      # metres between two measures of the free width


def free_width(name, c):
    """How far from the middle of the street a body can stand, every half metre and on each side:
    the nearest thing between knee and head height. Passers-by never stand inside goods or walls."""
    turn = {"turn_left": 1, "derb_left": 1, "turn_right": -1, "derb_right": -1}.get(name, 0)
    free = {-1: [6.0] * int(30 / STEP), 1: [6.0] * int(30 / STEP)}

    def place(p):
        if not turn or p.y <= 10 and p.x * turn > -TURN_RADIUS:
            return (p.y, p.x) if not turn or p.y <= 10 else None
        x, y = p.x * turn + TURN_RADIUS, p.y - 10
        if x <= 0:
            return 20 - x, (y - TURN_RADIUS) * turn
        return 10 + math.atan2(y, x) * TURN_RADIUS, (math.hypot(x, y) - TURN_RADIUS) * turn
    for face in c.faces:
        v = [c.verts[i] for i in face]
        if max(p.z for p in v) < 0.3 or min(p.z for p in v) > 1.85:
            continue
        # Points all over the face, so that large walls count too.
        n = max(1, math.ceil(max((a - b).length for a in v for b in v) / 0.3))
        for k in range(1, len(v) - 1):
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    p = v[0] + (v[k] - v[0]) * (i / n) + (v[k + 1] - v[0]) * (j / n)
                    if not 0.3 <= p.z <= 1.85:
                        continue
                    s, x = place(p)
                    index = int(s / STEP)
                    if 0 <= index < len(free[1]) and abs(x) > 0.05:
                        side = 1 if x > 0 else -1
                        free[side][index] = min(free[side][index], abs(x))
    return {("left" if k < 0 else "right"): [round(w, 2) for w in v] for k, v in free.items()}


if __name__ == "__main__":
    wanted = [a for a in sys.argv[sys.argv.index("--") + 2:] if a != "doors"] or list(CHUNKS)
    DOORS_ONLY = "doors" in sys.argv
    for name in wanted:
        chunk = CHUNKS[name]()
        # The doors of the houses on the walls of the street: (side, metre). Not those round a bend.
        if not any(q in name for q in ("left", "right", "square")):
            doors = sorted((round(at.y, 2), 1 if at.x > 0 else -1) for at in chunk.doors if 3.0 < at.y < 27.0 and abs(at.x) < 3.0)
            (ROOT / "tools/art/doors").mkdir(exist_ok=True)
            (ROOT / f"tools/art/doors/{name}.json").write_text(json.dumps(doors), encoding="utf-8")
        if DOORS_ONLY:
            continue
        export(name, chunk)
        # Blender's y is forwards: -z in Godot.
        spots = [[who, round(at.x, 2), round(at.z, 2), round(-at.y, 2), round(math.degrees(math.atan2(way.x, -way.y)), 1)] for who, at, way in chunk.spots]
        (ROOT / "tools/art/spots").mkdir(exist_ok=True)
        (ROOT / f"tools/art/spots/{name}.json").write_text(json.dumps(spots), encoding="utf-8")
        (ROOT / "tools/art/free").mkdir(exist_ok=True)
        (ROOT / f"tools/art/free/{name}.json").write_text(json.dumps(free_width(name, chunk)), encoding="utf-8")
