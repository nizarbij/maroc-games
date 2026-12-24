"""Builds the grocer's shop (hanout) of Babouch, with its light already computed.

blender --background --python build_hanout.py -- <project folder> [samples] [size]

Writes maps/hanout/models/hanout.glb (the room and everything on its shelves), products.glb (one
of each thing that can be bought, standing at its place on the counter) and textures/light.png:
the light of a real path tracer (Cycles) on every surface of the room. The game only multiplies
the colours with that picture, so soft shadows and bounced light cost nothing while playing.
light.png holds the square root of the light divided by RANGE.

Every surface is a small grid of points (a patch). A patch has its own rectangle in light.png.
Blender axes: x to the right, y into the shop, z up. Godot turns that into x, z = -y, y = z.
"""
import math
import pathlib
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
ROOT = pathlib.Path(ARGS[0])
SAMPLES = int(ARGS[1]) if len(ARGS) > 1 else 128
SIZE = int(ARGS[2]) if len(ARGS) > 2 else 2048
OUT = ROOT / "maps/hanout"
(OUT / "models").mkdir(parents=True, exist_ok=True)
RANGE = 3.0
BIG = 1.4               # the goods are larger than life: they must be readable
rng = random.Random(11)

COUNTER_Z, COUNTER_D, HALF = 0.95, 0.80, 2.25
BACK, HIGH = 2.60, 2.75
ROWS = [(0.05, 0.0), (0.30, 0.12), (0.55, 0.24)]           # y and height of the three steps
FIRST, PITCH = 0.55, 0.30                                  # x of the first column, distance to the next
# Which good stands where: three rows, from the left to the right.
STOCK = [[19, 0, 1, 2, 4, 7, 6, 17], [3, 5, 8, 9, 10, 23, 16, 22], [12, 13, 14, 15, 18, 11, 20, 21]]

PACKS = (*range(11), 19, 23)                              # biscuits in a sealed wrapper


def rgb(code):
    c = [int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


WHITE = (1.0, 1.0, 1.0)


class Patch:
    def __init__(self, points, uv, tint, mat, smooth):
        self.p, self.uv, self.tint, self.mat, self.smooth = points, uv, tint, mat, smooth


class Things:
    """A list of patches. Points run to the right (i) and up (j), seen from outside."""

    def __init__(self):
        self.all = []

    def grid(self, m, nu, nv, at, uv=None, tint=WHITE, mat="paint", smooth=False):
        i, j = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
        x, y, z = (np.broadcast_to(np.asarray(k, float), i.shape) for k in at(i, j))
        pts = np.stack([x, y, z, np.ones_like(i)], -1) @ np.array(m).T
        u, v = uv(i, j) if uv else (i * 0, j * 0)
        self.all.append(Patch(pts[..., :3], np.stack([np.broadcast_to(u, i.shape), np.broadcast_to(v, i.shape)], -1), tint, mat, smooth))

    def add(self, other, m=None):
        for q in other.all:
            p = q.p if m is None else (np.concatenate([q.p, np.ones(q.p.shape[:2] + (1,))], -1) @ np.array(m).T)[..., :3]
            self.all.append(Patch(p, q.uv, q.tint, q.mat, q.smooth))


def cell(c, u0=0.0, v0=0.0, u1=1.0, v1=1.0, lying=False):
    """The part of the wrapper sheet that covers a patch."""
    col, row = c % 4, c // 4

    def at(i, j):
        a, b = (j, 1 - i) if lying else (i, j)
        e = 0.006
        s, t = u0 + (u1 - u0) * a, v0 + (v1 - v0) * b
        return (col + e + (1 - 2 * e) * s) / 4, 1 - (row + 1 - (2 * e + (1 - 4 * e) * t)) / 8
    return at


def edge_of(c):
    return cell(c, 0.01, 0.04, 0.05, 0.96)


def metres(w, h):
    return lambda i, j: (i * w, j * h)


def box(g, m, x0, x1, y0, y1, z0, z1, faces="FTLR", tint=WHITE, mat="paint", front=None, side=None, cut=(1, 1)):
    w, d, h = x1 - x0, y1 - y0, z1 - z0
    lay = {"F": (w, h, lambda i, j: (x0 + w * i, y0, z0 + h * j)), "B": (w, h, lambda i, j: (x1 - w * i, y1, z0 + h * j)),
           "L": (d, h, lambda i, j: (x0, y1 - d * i, z0 + h * j)), "R": (d, h, lambda i, j: (x1, y0 + d * i, z0 + h * j)),
           "T": (w, d, lambda i, j: (x0 + w * i, y0 + d * j, z1)), "D": (w, d, lambda i, j: (x0 + w * i, y1 - d * j, z0))}
    for f in faces:
        a, b, at = lay[f]
        uv = front if f == "F" and front else (side if side else (metres(a, b) if mat == "boards" else None))
        g.grid(m, *cut, at, uv, tint, mat)


def lathe(g, m, profile, n=10, tint=WHITE, uv=None, mat="paint", start=-math.pi, end=math.pi):
    r, z = np.array(profile, float).T
    t = np.linspace(0, 1, len(profile))

    def at(i, j):
        a, rr = start + (end - start) * i, np.interp(j, t, r)
        return rr * np.sin(a), -rr * np.cos(a), np.interp(j, t, z)
    g.grid(m, n, len(profile) - 1, at, uv, tint, mat, True)


def wrapped(g, m, profile, c, n=7, mat="packs"):
    """The picture once in front and once behind."""
    lathe(g, m, profile, n, WHITE, cell(c), mat, -math.pi / 2, math.pi / 2)
    lathe(g, m, profile, n, WHITE, cell(c), mat, math.pi / 2, math.pi * 1.5)


def pillow(g, m, w, h, t, uv, back, up=False, nu=12, nv=7):
    """A sealed wrapper: full in the middle, flat and pressed at two ends."""
    def full(i, j):
        s, q = np.abs(2 * i - 1), np.abs(2 * j - 1)
        if up:
            s, q = q, s
        b = np.clip(1 - s ** 5, 0, 1) ** 0.6 * np.clip(1 - q ** 3, 0, 1) ** 0.55
        return np.where(s > 0.9, 0.0016, b * t / 2 + 0.0008)

    def shape(i, j, side):
        f = full(i, j)
        s, q = 2 * i - 1, 2 * j - 1
        thin = 1 - 0.05 * np.clip(f / (t / 2), 0, 1)
        return (s * w / 2 * (1 if not up else thin)) * (-side), side * f, h / 2 + q * h / 2 * (thin if not up else 1)
    g.grid(m, nu, nv, lambda i, j: shape(i, j, -1), uv, WHITE, "packs", True)
    g.grid(m, nu, nv, lambda i, j: shape(i, j, 1), back, WHITE, "packs", True)


I = Matrix.Identity(4)


def move(x=0.0, y=0.0, z=0.0, turn=0.0, lean=0.0, size=1.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(lean, 4, "X") @ Matrix.Scale(size, 4)


BOTTLE = [(0.0, 0.0), (0.034, 0.0), (0.037, 0.012), (0.037, 0.07)], [(0.0375, 0.07), (0.0375, 0.145)], [(0.037, 0.145), (0.034, 0.175), (0.016, 0.215), (0.013, 0.235)], [(0.0165, 0.235), (0.0165, 0.256), (0.0, 0.256)]


def bottle(g, m, c, tint, cap="e8e8e8"):
    low, label, neck, top = BOTTLE
    lathe(g, m, low, 12, rgb(tint)); wrapped(g, m, label, c, 6); lathe(g, m, neck, 12, rgb(tint)); lathe(g, m, top, 10, rgb(cap))


def good(c):
    """One thing to buy, standing on the origin, life size."""
    g = Things()
    if c in PACKS:
        pillow(g, I, 0.17, 0.085, 0.030, cell(c), edge_of(c))
    elif c == 11:
        pillow(g, I, 0.13, 0.165, 0.05, cell(c, 0.48, 0.0, 1.0, 1.0), edge_of(c), True, 9, 12)
    elif c <= 15:
        box(g, I, -0.038, 0.038, -0.025, 0.025, 0, 0.155, "FBLRT", WHITE, "packs", cell(c, lying=True), cell(c, 0.02, 0.05, 0.05, 0.12))
        lathe(g, move(0.018, 0.0, 0.150, 0.0, -0.25), [(0.0028, 0.0), (0.0028, 0.045)], 6, rgb("ffffff"))
    elif c == 16:
        wrapped(g, I, [(0.026, 0.0), (0.036, 0.070)], c); lathe(g, I, [(0.040, 0.070), (0.040, 0.074), (0.0, 0.075)], 14, rgb("f2f4f8"))
    elif c == 17:
        lathe(g, I, [(0.003, 0.0), (0.003, 0.075)], 6, rgb("ffffff"))
        for a in (0, 1):
            lathe(g, I, [(0.024 * math.sin(k * math.pi / 8), 0.092 - 0.024 * math.cos(k * math.pi / 8)) for k in range(9)], 8, WHITE, cell(c, 0.25, 0.0, 0.75, 1.0), "packs", a * math.pi - math.pi / 2, a * math.pi + math.pi / 2)
    elif c == 18:
        bottle(g, I, c, "8fbf2a", "2a8a3a")
    elif c == 20:
        box(g, I, -0.075, 0.075, -0.03, 0.03, 0, 0.078, "FBLRT", WHITE, "packs", cell(c), edge_of(c))
    elif c == 21:
        wrapped(g, I, [(0.055, 0.0), (0.057, 0.02), (0.046, 0.10), (0.030, 0.17), (0.013, 0.205)], c); lathe(g, I, [(0.013, 0.205), (0.020, 0.222), (0.0, 0.224)], 10, rgb("f4f6fa"))
    elif c == 22:
        lathe(g, I, [(0.060, 0.0), (0.082, 0.008), (0.088, 0.018), (0.076, 0.030), (0.045, 0.036), (0.0, 0.038)], 20, WHITE, cell(c, 0.1, 0.1, 0.9, 0.9), "packs")
    return g


def paper_bag():
    """Open at the top, wider there. The game puts the bought things into it."""
    g = Things()
    kraft = (rgb("c79a62"), rgb("7d5a34"))
    low, high = (0.12, 0.075, 0.0), (0.135, 0.09, 0.30)
    round_it = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    # Every side is folded: a few strips that catch the light differently, and a printed band.
    folds = [(0.0, 0.18, 0.90), (0.18, 0.5, 1.06), (0.5, 0.82, 0.98), (0.82, 1.0, 0.86)]
    for k in range(4):
        (ax, ay), (bx, by) = round_it[k], round_it[(k + 1) % 4]
        for inside in (0, 1):
            for f0, f1, shade in folds:
                for z0, z1, paint in ((0.0, 0.42, kraft[0]), (0.42, 0.56, rgb("a8321e")), (0.56, 1.0, kraft[0])) if not inside else ((0.0, 1.0, kraft[1]),):
                    def at(i, j, s=0.996 if inside else 1.0):
                        f = f0 + (f1 - f0) * (1 - i if inside else i)
                        z = z0 + (z1 - z0) * j
                        w, d = low[0] + (high[0] - low[0]) * z, low[1] + (high[1] - low[1]) * z
                        out = 1 - 0.05 * np.sin(f * math.pi) * np.sin(z * math.pi)
                        return (ax + (bx - ax) * f) * w * s * out, (ay + (by - ay) * f) * d * s * out, high[2] * z + 0.005 * np.sign(np.sin(f * 40)) * (z > 0.99)
                    g.grid(I, 6, 3, at, None, tuple(v * shade for v in paint))
    box(g, I, -0.12, 0.12, -0.075, 0.075, 0.0, 0.004, "T", kraft[1])
    # The two handles meet over the middle, where a hand closes around them.
    for y in (-0.088, 0.088):
        for side in (1, -1):
            def strap(i, j, y=y, side=side):
                up = np.sin(math.pi * i) ** 0.6
                return (-0.060 * np.cos(math.pi * (1 - i if side < 0 else i)), y * (1 - 0.93 * up) + 0.010 * (j - 0.5), 0.285 + 0.140 * up)
            g.grid(I, 18, 1, strap, None, rgb("5a3a1e"))
    return g


def tray(g, m, w, d, h, c):
    """An open carton with a low front."""
    t = rgb("c89a62")
    box(g, m, -w / 2, w / 2, 0, 0.004, 0, h * 0.45, "FTB", WHITE, "packs", cell(c, 0.0, 0.0, 1.0, 0.25), edge_of(c))
    box(g, m, -w / 2, -w / 2 + 0.004, 0, d, 0, h, "LRT", t); box(g, m, w / 2 - 0.004, w / 2, 0, d, 0, h, "LRT", t)
    box(g, m, -w / 2, w / 2, d - 0.004, d, 0, h, "FT", t)


def display(c):
    """A good with many of its kind, for the counter. Returns the patches and the place of the front one."""
    g, one = Things(), good(c)
    if c in PACKS:
        step, many = 0.030, 5
        tray(g, I, 0.26, 0.21, 0.07, c)
        spots = [move(rng.uniform(-0.004, 0.004), 0.018 + step * k, 0.012 + 0.012 * k, rng.uniform(-0.02, 0.02), -0.42, BIG) for k in range(many)]
    elif c == 11:
        spots = [move((k % 2 - 0.5) * 0.03, 0.05 + 0.055 * k, 0.0, 0.05 * (-1) ** k, -0.15, BIG) for k in range(3)]
    elif c <= 15:
        spots = [move((k % 2 - 0.5) * 0.125, 0.045 + 0.09 * (k // 2), 0, rng.uniform(-0.05, 0.05), 0, BIG) for k in range(4)]
    elif c == 16:
        spots = [move((k % 2 - 0.5) * 0.12, 0.06 + 0.115 * (k // 2 % 2), 0.105 * (k // 4), rng.uniform(-0.3, 0.3), 0, BIG) for k in range(8)]
    elif c == 17:
        wrapped(g, move(0, 0.1, 0), [(0.075, 0.0), (0.085, 0.10)], c, 9); lathe(g, move(0, 0.1, 0), [(0.085, 0.10), (0.0, 0.085)], 16, rgb("7a1040"))
        spots = [Matrix.Translation((0, 0.1, 0.06)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(t, 4, "X") @ Matrix.Scale(BIG, 4) for a, t in [(0, 0.35)] + [(k * 1.05, 0.62) for k in range(6)] + [(k * 1.57 + 0.5, 0.22) for k in range(4)]]
    elif c == 18:
        spots = [move((k % 2 - 0.5) * 0.12, 0.06 + 0.11 * (k // 2), 0, rng.uniform(-0.2, 0.2), 0, 1.1) for k in range(4)]
    elif c == 20:
        spots = [move(rng.uniform(-0.006, 0.006), 0.05 + 0.09 * (k % 2), 0.11 * (k // 2), rng.uniform(-0.05, 0.05), 0, BIG) for k in range(4)]
    elif c == 21:
        spots = [move(-0.055, 0.06, 0, 0.2, 0, 1.0), move(0.065, 0.09, 0, -0.3, 0, 1.0), move(0.0, 0.17, 0, 0.4, 0, 1.0)]
    else:
        spots = [move(0.0, 0.05, 0.045, 0.3, 0.95, 1.25), move(0.02, 0.10, 0.0, 1.0, 0, 1.3), move(-0.02, 0.10, 0.05, 2.0, 0.05, 1.3), move(0.01, 0.11, 0.10, 0.4, -0.04, 1.3)]
    for m in spots:
        g.add(one, m)
    return g, spots[0]


# --- The shelves --------------------------------------------------------------------------

def fill(g, m, width, high):
    """A shelf, from its left end to its right end: every kind several times, as a grocer does."""
    x = 0.02
    while x < width - 0.08:
        kind = rng.choice(["carton", "carton", "carton", "packs", "packs", "juice", "can", "can", "bottle", "jar", "tea", "sugar"])
        runs = rng.randint(2, 4)
        c = rng.randint(24, 31)
        if kind in ("carton", "packs", "tea"):
            if kind == "packs":
                c, w, h, d, runs = rng.choice(PACKS), 0.17, 0.085, 0.16, rng.randint(1, 2)
            elif kind == "tea":
                c, w, h, d = 20, 0.14, 0.075, 0.12
            else:
                w = rng.uniform(0.15, 0.24); h, d, runs = w * 0.5, 0.2, rng.randint(1, 2)
            for _ in range(runs):
                if x + w > width:
                    break
                for k in range(rng.randint(2, 4)):
                    if (k + 1) * h < high - 0.03:
                        a = x + rng.uniform(0, 0.006)
                        box(g, m, a, a + w - 0.006, 0.03 + rng.uniform(0, 0.02), 0.03 + d, k * h, (k + 1) * h - 0.002, "FTLR", WHITE, "packs", cell(c), edge_of(c))
                x += w
        else:
            c = {"juice": rng.randint(12, 15), "sugar": 21}.get(kind, c)
            w = {"juice": 0.082, "can": 0.078, "bottle": 0.085, "jar": 0.10, "sugar": 0.125}[kind]
            tint = rng.choice(["c8801c", "8a1c1c", "e0b020", "2c6a2c", "3a1a10", "d8d8c8"])
            for _ in range(runs + 1):
                if x + w > width:
                    break
                o = m @ move(x + w / 2, 0.07 + rng.uniform(0, 0.015), 0, rng.uniform(-0.25, 0.25))
                if kind == "juice":
                    box(g, o, -0.038, 0.038, -0.025, 0.12, 0, 0.155, "FTLR", WHITE, "packs", cell(c, lying=True), cell(c, 0.02, 0.05, 0.05, 0.12))
                elif kind == "can":
                    for k in range(2 if high > 0.26 else 1):
                        q = o @ move(0, 0, 0.112 * k)
                        wrapped(g, q, [(0.036, 0.004), (0.036, 0.106)], c, 5); lathe(g, q, [(0.036, 0.106), (0.034, 0.110), (0.0, 0.108)], 10, rgb("c8ccd0"))
                elif kind == "bottle":
                    bottle(g, o, c, tint, rng.choice(["e8e8e8", "c01c1c", "e0b020"]))
                elif kind == "jar":
                    lathe(g, o, [(0.040, 0.0), (0.044, 0.01), (0.044, 0.05)], 12, rgb(tint)); wrapped(g, o, [(0.0445, 0.05), (0.0445, 0.10)], c, 5)
                    lathe(g, o, [(0.044, 0.10), (0.036, 0.125)], 12, rgb(tint)); lathe(g, o, [(0.040, 0.125), (0.040, 0.145), (0.0, 0.147)], 12, rgb("d8a83a"))
                else:
                    g.add(good(21), o)
                x += w
        x += rng.uniform(0.005, 0.03)


def shelves(g, m, width, levels, depth=0.28):
    wood = rgb("d8c3a0")
    for a, b in zip(levels, levels[1:] + [levels[-1] + 0.33]):
        box(g, m, 0, width, 0, depth, a - 0.022, a, "FTD", wood, "boards", cut=(6, 1))
        fill(g, m @ move(0, 0, a), width, b - a - 0.022)
    many = max(2, round(width / 1.1) + 1)
    for k in range(many):
        x = (width - 0.03) * k / (many - 1)
        box(g, m, x, x + 0.03, -0.004, depth, levels[0] - 0.02, HIGH, "FLR", wood, "boards")


def room():
    g = Things()
    wall, wood = rgb("e9e2cf"), rgb("b98a58")
    g.grid(I, 8, 6, lambda i, j: (-HALF + 2 * HALF * i, BACK, HIGH * j), None, wall)
    g.grid(I, 8, 6, lambda i, j: (-HALF, -0.05 + (BACK + 0.05) * i, HIGH * j), None, wall)
    g.grid(I, 8, 6, lambda i, j: (HALF, BACK - (BACK + 0.05) * i, HIGH * j), None, wall)
    g.grid(I, 2, 2, lambda i, j: (-HALF + 2 * HALF * i, BACK * j, 0 * i), None, rgb("9a8e7c"))
    g.grid(I, 6, 4, lambda i, j: (-HALF + 2 * HALF * i, BACK * (1 - j), HIGH + 0 * i), metres(4.5, 2.6), rgb("e8dcc4"), "boards")
    for k in range(5):
        y = 0.12 + 0.6 * k
        box(g, I, -HALF, HALF, y, y + 0.09, HIGH - 0.12, HIGH, "FBD", rgb("9a6c42"), "boards", cut=(4, 1))
    levels = [0.62, 0.96, 1.30, 1.64, 1.98, 2.32]
    shelves(g, move(-HALF, BACK - 0.28, 0), 2 * HALF, levels)
    # The side walls: their front looks into the shop.
    shelves(g, move(-HALF + 0.28, 0.86, 0, math.pi / 2), BACK - 0.28 - 0.86, levels)
    shelves(g, move(HALF - 0.28, BACK - 0.28, 0, -math.pi / 2), BACK - 0.28 - 0.86, levels)
    # The counter: painted boards, a worn top.
    for k in range(18):
        a = -HALF + 0.25 * k
        box(g, I, a, a + 0.246, 0.0, 0.02, 0.0, 0.80, "FLR", rgb("1f7f86" if k % 2 else "23888f"), "boards")
    box(g, I, -HALF, HALF, -0.02, COUNTER_D, COUNTER_Z - 0.15, COUNTER_Z, "FTB", rgb("d2ab78"), "boards", cut=(12, 3))
    box(g, I, -HALF, HALF, -0.026, -0.02, COUNTER_Z - 0.035, COUNTER_Z + 0.004, "FT", rgb("c9ccd0"))
    for side in (-1, 1):
        a = FIRST - PITCH / 2
        x0, x1 = sorted((side * a, side * (a + 4 * PITCH)))
        for (y, up), red in zip(ROWS[1:], ("a8321e", "a8321e")):
            box(g, I, x0, x1, y - 0.02, COUNTER_D, COUNTER_Z, COUNTER_Z + up, "FTLR", rgb(red), "boards", cut=(4, 1))
    marks, spots = {}, {}
    for (y, up), row in zip(ROWS, STOCK):
        for k, c in enumerate(row):
            x = (k - 3.5) * PITCH + (FIRST - PITCH / 2) * (1 if k > 3 else -1)
            x = (FIRST + PITCH * (k - 4)) if k > 3 else -(FIRST + PITCH * (3 - k))
            things, first = display(c)
            at = move(x, y + 0.012, COUNTER_Z + up)
            g.add(things, at)
            spots[c] = at @ first
            z, front = (COUNTER_Z - 0.092, -0.022) if up == 0 else (COUNTER_Z + up - 0.060, y - 0.022)
            box(g, I, x - 0.115, x + 0.115, front - 0.003, front, z - 0.040, z + 0.040, "FTLR", rgb("fff8e4"))
            marks[c] = (x, front - 0.005, z)
    # The old scale in the middle, and a jar of sweets.
    s = move(-0.21, 0.42, COUNTER_Z)
    box(g, s, -0.09, 0.09, -0.06, 0.10, 0, 0.07, "FTLR", rgb("c8202a")); box(g, s, -0.012, 0.012, 0.0, 0.03, 0.07, 0.13, "FLR", rgb("9a9ca0"))
    lathe(g, s @ move(0, 0.015, 0.13), [(0.0, 0.0), (0.08, 0.008), (0.115, 0.03), (0.112, 0.03), (0.0, 0.012)], 22, rgb("c0c4c8"))
    # Crisps hang from the first beam.
    for k in range(9):
        x = -1.75 + 0.17 * k + (1.1 if k > 4 else 0) + (0.9 if k > 4 else 0)
        for j in range(2):
            g.add(good(11), move(x + rng.uniform(-0.01, 0.01), 0.20, HIGH - 0.36 - 0.20 * j, rng.uniform(-0.25, 0.25), 0, 1.15))
    return g, marks, spots


# --- Into Blender -------------------------------------------------------------------------

def pack(patches, size):
    """Every patch gets a rectangle in the picture of the light, as large as its surface asks for."""
    sizes = []
    for q in patches:
        a = np.linalg.norm(np.diff(q.p, axis=1), axis=-1).sum(1).max()
        b = np.linalg.norm(np.diff(q.p, axis=0), axis=-1).sum(0).max()
        middle = q.p.reshape(-1, 3).mean(0)
        # The counter is near, the floor is never seen.
        sizes.append((a, b, 1.7 if middle[1] < 0.9 and middle[2] > 0.7 else 1.0 if middle[2] > 0.5 else 0.3))
    low, high = 20.0, 2000.0
    for _ in range(24):
        dense = (low + high) / 2
        rects = [(max(2, math.ceil(a * k * dense)), max(2, math.ceil(b * k * dense))) for a, b, k in sizes]
        rects = [(min(w, 900), min(h, 900)) for w, h in rects]
        order = sorted(range(len(rects)), key=lambda n: -rects[n][1])
        x = y = tall = 0
        places = [None] * len(rects)
        for n in order:
            w, h = rects[n][0] + 4, rects[n][1] + 4
            if x + w > size:
                x, y, tall = 0, y + tall, 0
            tall = max(tall, h)
            places[n] = (x + 2, y + 2)
            x += w
        if y + tall <= size:
            low, best = dense, (rects, places)
        else:
            high = dense
    print("LIGHT", round(low), "points per metre,", len(patches), "patches")
    return best


def to_mesh(name, patches, light=None):
    verts, faces, uv, uv2, tints, mats, smooth = [], [], [], [], [], [], []
    names = sorted({q.mat for q in patches})
    for n, q in enumerate(patches):
        nv, nu = q.p.shape[:2]
        base = len(verts)
        verts += q.p.reshape(-1, 3).tolist()
        if light:
            (w, h), (px, py) = light[0][n], light[1][n]
            i, j = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
            two = np.stack([(px + 0.5 + i * (w - 1)) / SIZE, (py + 0.5 + j * (h - 1)) / SIZE], -1)
        for b in range(nv - 1):
            for a in range(nu - 1):
                ring = [(b, a), (b, a + 1), (b + 1, a + 1), (b + 1, a)]
                faces.append([base + r * nu + s for r, s in ring])
                uv += [q.uv[r, s] for r, s in ring]
                if light:
                    uv2 += [two[r, s] for r, s in ring]
                tints += [(*q.tint, 1.0)] * 4
                mats.append(names.index(q.mat)); smooth.append(q.smooth)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for m in names:
        mesh.materials.append(material(m if light else "goods"))
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uv, np.float32).ravel())
    if light:
        mesh.uv_layers.new(name="Light").data.foreach_set("uv", np.array(uv2, np.float32).ravel())
    col = mesh.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    col.data.foreach_set("color", np.array(tints, np.float32).ravel())
    mesh.color_attributes.active_color = col
    mesh.polygons.foreach_set("material_index", mats)
    mesh.polygons.foreach_set("use_smooth", smooth)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def dress(name, picture):
    """What the light needs to know: the colour of the surface."""
    m = material(name)
    t = m.node_tree
    t.nodes.clear()
    end, skin, tint = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeBsdfDiffuse"), t.nodes.new("ShaderNodeVertexColor")
    tint.layer_name = "Color"
    t.links.new(skin.outputs[0], end.inputs[0])
    if picture:
        im, mix, uv = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeMix"), t.nodes.new("ShaderNodeUVMap")
        im.image, uv.uv_map = bpy.data.images.load(str(ROOT / picture)), "UVMap"
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        t.links.new(uv.outputs[0], im.inputs[0]); t.links.new(im.outputs[0], mix.inputs[6]); t.links.new(tint.outputs[0], mix.inputs[7])
        t.links.new(mix.outputs[2], skin.inputs[0])
    else:
        t.links.new(tint.outputs[0], skin.inputs[0])
    return t


def lamp(at, to, size, power, colour):
    light = bpy.data.lights.new("lamp", "AREA")
    light.shape, light.size, light.size_y, light.energy, light.color = "RECTANGLE", *size, power, colour
    obj = bpy.data.objects.new("lamp", light)
    obj.location = at
    obj.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(obj)
    return obj


def bake(obj):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.max_bounces, scene.cycles.diffuse_bounces = SAMPLES, 6, 5
    scene.cycles.sample_clamp_indirect = 4.0
    scene.render.threads_mode, scene.render.threads = "FIXED", 11
    scene.world = bpy.data.worlds.new("w")
    scene.world.color = (0.02, 0.022, 0.025)
    # The street's daylight comes in over the customer's head, a tube burns over the grocer.
    lamp((0.0, -2.6, 2.5), (0, 0.6, 0.9), (4.5, 2.2), 95.0, (1.0, 0.95, 0.88))
    for x in (-0.9, 0.9):
        lamp((x, 1.45, HIGH - 0.14), (x, 1.45, 0), (1.2, 0.10), 21.0, (1.0, 0.90, 0.74))
    image = bpy.data.images.new("light", SIZE, SIZE, float_buffer=True, is_data=True)
    for name, picture in (("packs", "maps/hanout/textures/packs.png"), ("boards", "maps/medina/textures/wood.png"), ("paint", None)):
        t = dress(name, picture)
        node = t.nodes.new("ShaderNodeTexImage")
        node.image = image
        t.nodes.active = node
        node.select = True
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    obj.data.uv_layers.active = obj.data.uv_layers["Light"]
    scene.render.bake.margin_type, scene.render.bake.margin = "EXTEND", 2
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"})
    seen = np.empty(SIZE * SIZE * 4, np.float32)
    image.pixels.foreach_get(seen)
    seen = seen.reshape(SIZE, SIZE, 4)[..., :3]
    print("BAKED mean %.3f, brightest %.2f" % (seen[seen.sum(-1) > 0].mean(), np.percentile(seen, 99.8)))
    kept = np.ones((SIZE, SIZE, 4), np.float32)
    kept[..., :3] = np.sqrt(np.clip(seen / RANGE, 0, 1))
    small = bpy.data.images.new("kept", SIZE, SIZE, is_data=True)
    small.pixels.foreach_set(kept.ravel())
    small.filepath_raw, small.file_format = str(OUT / "textures/light.png"), "PNG"
    small.save()


def write(name):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"models/{name}.glb"), export_format="GLB", export_yup=True, export_vertex_color="ACTIVE",
                              export_materials="EXPORT", export_image_format="NONE", export_lights=False, export_cameras=False)


bpy.ops.wm.read_factory_settings(use_empty=True)
place, marks, spots = room()
for c, m in spots.items():
    obj = to_mesh(f"good_{c:02d}", good(c).all)
    obj.matrix_world = m
    tag = bpy.data.objects.new(f"tag_{c:02d}", None)
    tag.location = marks[c]
    bpy.context.scene.collection.objects.link(tag)
to_mesh("bag", paper_bag().all)
write("products")
bpy.ops.wm.read_factory_settings(use_empty=True)
obj = to_mesh("hanout", place.all, pack(place.all, SIZE))
print("BUILT", sum(len(p.vertices) - 2 for p in obj.data.polygons), "triangles")
write("hanout")
if SAMPLES:
    bake(obj)
print("DONE")
