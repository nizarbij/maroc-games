"""Builds the street of the third round: two garages face to face in a popular quarter of Casablanca.

blender -b --factory-startup -P build_massa.py -- <project folder>

x across (Simo's garage at -x, the other at +x), y along the street, away from the camera, z up.
After the owner's picture: concrete canopies, iron cages on the windows, washing, dishes on the
roofs, a grocer on the corner, old tyres and crates.
"""
import math
import pathlib
import random
import sys

from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(sys.argv[sys.argv.index("--") + 1])
import types

import build_medina as kit
from build_medina import Chunk, Frame, Rect, X, Y, Z, IRON, cable, cylinder

# Imported for its tools only.
source = (pathlib.Path(__file__).parent / "build_casablanca.py").read_text(encoding="utf-8").split("CHUNKS = {")[0]
C = types.ModuleType("casablanca_tools")
C.__file__ = str(pathlib.Path(__file__).parent / "build_casablanca.py")
exec(compile(source, C.__file__, "exec"), C.__dict__)
import casa_places as P
P.C = C

OUT = ROOT / "maps/massa/models"
OUT.mkdir(parents=True, exist_ok=True)
ROAD, FACE, KERB = 3.1, 5.2, 0.13
GOAL_W, GOAL_H = 3.4, 2.7       # the same numbers are in massa_config.tres
C.KERB = KERB
kit.TILE.update({"street": 5.0, "sidewalk": 1.9})
WHITE, CREAM, SAND, PINK = "f3efe5", "eadfc6", "dccdae", "dcae98"
DADO = "8d867b"
rng = random.Random(12)


# --- Pieces ----------------------------------------------------------------------

def cage(f, cx, w, z0, z1, out=0.16, tint="3a332e", belly=0.0):
    """Iron bars in front of a window, standing off the wall. `belly`: the bars swell towards the bottom."""
    c, hw, n = f.c, w / 2, max(4, round(w / 0.13))
    swell = lambda t: out + belly * math.sin(math.pi * min(1.0, t * 1.15)) * (1 - t * 0.5)
    steps = 6 if belly else 1
    for i in range(n + 1):
        u = cx - hw + w * i / n
        for k in range(steps):
            a, b = k / steps, (k + 1) / steps
            za, zb = z0 + (z1 - z0) * a, z0 + (z1 - z0) * b
            for s in (1, -1):
                q = [f.at(u - 0.007 * s, za, swell(a)), f.at(u + 0.007 * s, za, swell(a)), f.at(u + 0.007 * s, zb, swell(b)), f.at(u - 0.007 * s, zb, swell(b))]
                c.poly("metal", q, [(0, 0)] * 4, tint)
            q = [f.at(u, za, swell(a) - 0.012), f.at(u, za, swell(a)), f.at(u, zb, swell(b)), f.at(u, zb, swell(b) - 0.012)]
            P.both(c, "metal", q, [(0, 0)] * 4, tint)
    for t in ([0.0, 0.33, 0.66, 1.0] if z1 - z0 > 1.2 else [0.0, 0.5, 1.0]):
        z = z0 + (z1 - z0) * t
        f.box("metal", cx - hw, cx + hw, z - 0.012, z + 0.012, swell(t) - 0.02, swell(t) + 0.004, tint, 9, True)
        for u, way in ((cx - hw, 1), (cx + hw, -1)):
            q = [f.at(u, z - 0.012, 0), f.at(u, z - 0.012, swell(t)), f.at(u, z + 0.012, swell(t)), f.at(u, z + 0.012, 0)]
            P.both(c, "metal", q, [(0, 0)] * 4, tint)


def tyre(c, at, lean=None, r=0.32, wide=0.2, tint="2b2a2b"):
    """An old tyre, lying down, or leaning on a wall: `lean` is the way it falls."""
    if lean is None:
        axis, middle = Z, Vector(at) + Z * wide / 2
    else:
        lean = Vector(lean).normalized()
        tilt = math.radians(17)
        axis = lean * math.cos(tilt) - Z * math.sin(tilt) * -1
        middle = Vector(at) + Z * (r * math.cos(tilt) + wide * 0.2)
    axis = axis.normalized()
    a = axis.orthogonal().normalized()
    b = axis.cross(a)
    h = wide / 2
    line = [(0.60, -0.62), (0.66, -0.96), (0.80, -1.0), (0.93, -0.92), (0.995, -0.66), (1.0, 0.0), (0.995, 0.66), (0.93, 0.92), (0.80, 1.0), (0.66, 0.96), (0.60, 0.62), (0.58, 0.0), (0.60, -0.62)]
    n = 26
    way = lambda i: a * math.cos(2 * math.pi * i / n) + b * math.sin(2 * math.pi * i / n)
    for k in range(len(line) - 1):
        (r0, h0), (r1, h1) = line[k], line[k + 1]
        for i in range(n):
            q, slope = [], []
            for j, (q_r, q_h) in ((i, (r0, h0)), (i + 1, (r0, h0)), (i + 1, (r1, h1)), (i, (r1, h1))):
                q.append(middle + way(j) * r * q_r + axis * h * q_h)
                slope.append((way(j) * (h1 - h0) * h - axis * (r1 - r0) * r).normalized())
            tread = 4 <= k <= 5 and i % 2
            c.normals[len(c.faces)] = slope
            c.poly("paint", q, [(0, 0)] * 4, "1d1c1d" if tread else tint)


def canopy(f, u0, u1, z, out, tint="b9b0a0", edge="5e8f98"):
    """The concrete slab over the garages: thicker at the wall, stained, with a painted edge."""
    c = f.c
    a, b = [(0, z + 0.34), (out, z + 0.12)], [(0, z), (out, z - 0.02)]
    q = lambda u, p: f.at(u, p[1], p[0])
    n = max(1, round((u1 - u0) / 1.2))
    for i in range(n):
        s, t = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        uv = lambda *p: [(x / 3.5, y / 3.5) for x, y in p]
        c.poly("plaster", [q(s, a[1]), q(t, a[1]), q(t, a[0]), q(s, a[0])], uv((s, 0), (t, 0), (t, out), (s, out)), tint)
        c.poly("plaster", [q(s, b[0]), q(t, b[0]), q(t, b[1]), q(s, b[1])], uv((s, 0), (t, 0), (t, out), (s, out)), "a39a8a")
        c.poly("plaster", [q(s, b[1]), q(t, b[1]), q(t, a[1]), q(s, a[1])], uv((s, 0), (t, 0), (t, 0.2), (s, 0.2)), edge)
    for u, turn in ((u0, 1), (u1, -1)):
        side = [q(u, b[0]), q(u, b[1]), q(u, a[1]), q(u, a[0])]
        c.poly("plaster", side[::turn], [(0, 0), (0.3, 0), (0.3, 0.1), (0, 0.1)][::turn], edge)


def lintel(f, cx, w, h, depth, tint):
    """The top of an opening, closed for the eye and for the sun."""
    q = [f.at(cx - w / 2, h, -depth - 0.05), f.at(cx + w / 2, h, -depth - 0.05), f.at(cx + w / 2, h, 0), f.at(cx - w / 2, h, 0)]
    P.both(f.c, "plaster", q, [(0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05)], tint)


def doorway(f, cx, w, h, tint, depth=0.14, stone="bba98a", mat="wood"):
    """A closed door set back in the wall."""
    f.rect(mat, cx - w / 2, cx + w / 2, 0, h, tint, -depth)
    for u, across, out in ((cx - w / 2, -f.n, 0), (cx + w / 2, f.n, -depth)):
        f.c.patch("plaster", f.at(u, 0, out), across * depth, Z * h, stone, 9)
    lintel(f, cx, w, h, depth, stone)
    if mat == "wood":
        f.box("wood", cx - 0.02, cx + 0.02, 0, h, -depth, -depth + 0.03, "2e2119")
        f.box("metal", cx + 0.07, cx + 0.1, 1.0, 1.16, -depth, -depth + 0.05, "b08a3e", 9, True)


def roller(f, cx, w, h, tint, frame, depth=0.16, open_to=0.0, side=0.16):
    """A rolling shutter in its painted frame. `open_to`: how high it was lifted."""
    c, hw = f.c, w / 2
    f.rect("shutter", cx - hw, cx + hw, open_to, h, tint, -depth, 1.2)
    f.box("metal", cx - hw, cx + hw, open_to, open_to + 0.07, -depth, -depth + 0.05, "6b6a66", 9, True)
    for u, across, out in ((cx - hw, -f.n, 0), (cx + hw, f.n, -depth)):
        c.patch("plaster", f.at(u, 0, out), across * depth, Z * h, frame, 9)
    lintel(f, cx, w, h, depth, frame)
    for a, b in ((cx - hw - side, cx - hw), (cx + hw, cx + hw + side)):
        f.box("plaster", a, b, 0, h + 0.42, 0, 0.05, frame, 1.2)
    f.box("plaster", cx - hw - side, cx + hw + side, h, h + 0.42, 0, 0.06, frame, 1.2, True)
    if open_to < 0.1:
        # Padlock and the handle to pull it down.
        f.box("metal", cx - 0.12, cx + 0.12, 0.18, 0.22, -depth, -depth + 0.05, "494844", 9, True)
        f.box("metal", cx - 0.03, cx + 0.03, 0.08, 0.16, -depth, -depth + 0.045, "b08a3e", 9, True)


def dado(f, w, holes, high=1.3, tint=DADO):
    """The rough grey bottom of the walls, that hides the splashes."""
    marks = sorted([0.0, w] + [v for h in holes for v in (h.cx - h.hw, h.cx + h.hw)])
    for a, b in zip(marks[::2], marks[1::2]):
        if b - a > 0.02:
            f.box("plaster", a, b, 0, high, 0, 0.03, tint, 1.2)


def blind(f, cx, w, z0, z1, tint, down=1.0):
    """A roller blind in front of the glass, let down by the share `down`."""
    f.rect("shutter", cx - w / 2 + 0.03, cx + w / 2 - 0.03, z1 - (z1 - z0) * down, z1, tint, -0.1, 9)


def upstairs(f, w, base, floors, tint, bays, plan, storey=3.0, cap=True, cages="3a332e"):
    """Upper floors. `plan(floor, bay)`: "cage", "belly", "blind", "plain", "balcony", "loggia" or None."""
    c, high, holes, spots = f.c, base + floors * storey, [], []
    for k in range(floors):
        for b in range(bays):
            kind = plan(k, b)
            if kind is None:
                continue
            cx = w * (b + 0.5) / bays
            z = base + k * storey
            low, top, size = (z + 0.12, z + 2.4, 1.1) if kind in ("balcony", "loggia") else (z + 0.95, z + 2.35, 1.05)
            holes.append(Rect(cx, size / 2, low, top))
            spots.append((kind, cx, size, low, top))
    f.wall("plaster", 0, w, base, high, tint, holes, 0.0, 1.6)
    for kind, cx, size, low, top in spots:
        C.pane(f, cx, size, low, top, 0.18)
        if kind in ("cage", "belly", "plain"):
            f.box("plaster", cx - size / 2 - 0.1, cx + size / 2 + 0.1, low - 0.09, low, 0, 0.1, "d9d0bd", 9, True)
            f.box("plaster", cx - size / 2 - 0.16, cx + size / 2 + 0.16, top + 0.1, top + 0.18, 0, 0.28, "d9d0bd", 9, True)
        if kind in ("cage", "belly"):
            cage(f, cx, size + 0.12, low - 0.05, top + 0.04, 0.14, cages, 0.16 if kind == "belly" else 0.0)
        if kind == "blind" or (kind == "plain" and rng.random() < 0.5):
            blind(f, cx, size, low, top, rng.choice(["9c7a62", "cfc4ac", "8d9a94"]), rng.choice([1.0, 0.7, 0.45]))
        if kind in ("balcony", "loggia"):
            a, b, out = cx - 1.15, cx + 1.15, 0.95
            line = C.slab(f, a, b, low, out, "d8cdb8")
            C.parapet(f, line, low, 0.55 if kind == "balcony" else 0.85, tint)
            if kind == "balcony":
                C.rail(f, a, b, low + 0.1, out - 0.02, cages)
                C.clothes(f, a + 0.05, b - 0.05, low + 1.75, out + 0.04, rng)
            else:
                cage(Frame(c, f.at(0, 0, out - 0.12), f.u), cx, 2.24, low + 0.85, low + 2.35, 0.1, cages)
                C.slab(f, a, b, low + 2.5, out + 0.05, "d8cdb8", 0.14)
            for s in (a + 0.15, b - 0.3):
                f.box("plaster", s, s + 0.15, low - 0.5, low - 0.16, 0, 0.5, tint, 9, True)
        if kind == "blind" and rng.random() < 0.5:
            C.air_unit(f, min(max(cx + 1.0, 0.45), w - 0.45), low + 0.2)
    if cap:
        f.box("plaster", -0.04, w + 0.04, high, high + 0.85, -0.22, 0.07, "e8e0cf", 3, True)
        for _ in range(max(1, int(w // 3))):
            C.dish(c, f.at(rng.uniform(0.6, w - 0.6), high + 0.7, -0.7), rng.uniform(-2.4, -0.7))
        for _ in range(2):
            aerial(c, f.at(rng.uniform(0.5, w - 0.5), high + 0.7, -0.6))
    return high


def aerial(c, base):
    """The old television aerials nobody took down."""
    tall = rng.uniform(1.6, 2.8)
    cylinder(c, base, 0.018, 0.014, tall, IRON, 5, "metal")
    for i in range(5):
        h = 0.42 - 0.05 * i
        cable(c, base + Vector((-h, 0.16 * i - 0.3, tall - 0.12)), base + Vector((h, 0.16 * i - 0.3, tall - 0.12)), 0.0, IRON, 0.008, 1)
    cable(c, base + Vector((0, -0.34, tall - 0.12)), base + Vector((0, 0.4, tall - 0.12)), 0.0, IRON, 0.01, 1)


def wires(f, w, z, n=3):
    for i in range(n):
        cable(f.c, f.at(0, z + 0.09 * i, 0.05), f.at(w, z + 0.09 * i + rng.uniform(-0.1, 0.1), 0.05), rng.uniform(0.06, 0.18), "26231f", 0.013, 8)
    for u in (w * 0.2, w * 0.7):
        f.box("metal", u, u + 0.24, z - 0.12, z + 0.26, 0, 0.1, "8f8a7e", 9, True)


def sides(f, w, high, depth, tint):
    P.closed_sides(f, w, 0.0, high, depth, tint)
    f.c.patch("plaster", f.at(0, high, 0), f.u * w, -f.n * depth, "b7ac98", 3)


def workshop(f, u0, u1, high):
    """What the half-lifted shutter lets us see of the mechanic's garage."""
    c, d = f.c, 2.4
    c.patch("plaster", f.at(u0, 0, 0), -f.n * d, Z * high, "6d675c", 1.2)
    c.patch("plaster", f.at(u1, 0, -d), f.n * d, Z * high, "6d675c", 1.2)
    c.patch("sidewalk", f.at(u0, 0.004, -d), f.n * d, f.u * (u1 - u0), "6a655c")
    c.patch("plaster", f.at(u0, high, -d), f.n * d, f.u * (u1 - u0), "4a463f")
    back = Frame(c, f.at(0, 0, -d), f.u)
    back.rect("plaster", u0, u1, 0, 1.2, "35568f", 0.0)
    back.rect("plaster", u0, u1, 1.2, high, "b9b2a3", 0.0)
    P.picture(back, "tools", u0 + 0.15, u0 + 0.95, 1.1, 2.6, 0.02, "c8c0b4")
    # The red trolley with its drawers, and an engine on a stand.
    f.box("metal", u0 + 0.3, u0 + 0.95, 0.12, 0.92, -1.5, -1.0, "b0231d", 9)
    for i in range(4):
        f.box("metal", u0 + 0.34, u0 + 0.91, 0.18 + 0.18 * i, 0.32 + 0.18 * i, -1.0, -0.985, "c93a30")
    for i in range(5):
        cylinder(c, f.at(u0 + 0.36 + 0.13 * i, 0.92, -1.25), 0.04, 0.035, 0.1 + 0.04 * (i % 3), rng.choice(["d8a02a", "8e9499", "2f6690", "b5432e"]), 8, "metal")
    f.box("metal", u1 - 0.75, u1 - 0.25, 0.35, 0.8, -1.7, -1.2, "57585a", 9, True)
    for i in range(3):
        tyre(c, f.at(u1 - 0.45, 0.2 * i, -0.75))


# --- The street ------------------------------------------------------------------

def ground(c):
    c.patch("street", Vector((-ROAD, -14, 0)), X * 2 * ROAD, Y * 27.5, "ffffff", 0.9)
    c.patch("street", Vector((-46, 13.5, 0)), X * 92, Y * 7.0, "ffffff", 2.0)
    c.patch("street", Vector((-8.4, 20.5, 0)), X * 5.4, Y * 46, "ffffff", 2.0)
    # Oil, dust and old repairs, painted with soft edges by stains.png (four stains in a square).
    for x, y, r, k, tint in ((-1.7, 2.4, 1.3, 0, "ffffff"), (1.4, -1.9, 1.0, 1, "ffffff"), (0.3, 6.1, 1.6, 2, "ffffff"), (-0.6, -4.6, 1.7, 3, "ffffff"), (2.0, 3.7, 0.8, 1, "ffffff"), (-2.3, -0.9, 0.7, 0, "ffffff"),
                             (1.0, 0.7, 0.6, 2, "ffffff"), (-1.2, 8.9, 1.5, 3, "ffffff"), (1.9, 9.8, 1.2, 0, "ffffff"), (-3.9, 3.4, 0.9, 1, "ffffff"), (4.1, -0.4, 0.8, 2, "ffffff"), (0.9, -7.4, 1.5, 2, "ffffff")):
        z = 0.006 if abs(x) < ROAD else KERB + 0.006
        u, v = (k % 2) / 2, (k // 2) / 2
        c.patch("stains", Vector((x - r, y - r, z)), X * 2 * r, Y * 2 * r, tint, 9, lambda s, q: (u + s / 2, v + q / 2))
    for side in (-1, 1):
        a, b = sorted((side * ROAD, side * (FACE + 0.3)))
        far = 13.5 if side < 0 else 11.2
        c.patch("sidewalk", Vector((a, -14, KERB)), X * (b - a), Y * (far + 14), "c08a78", 0.8)
        n = 24
        for i in range(n):
            y, d = -14 + (far + 14) * i / n, (far + 14) / n
            tint = rng.choice(["a9a298", "b5ada1", "9d968c"])
            x = side * ROAD
            o, way = (Vector((x, y + d, 0)), Y * -d) if side > 0 else (Vector((x, y, 0)), Y * d)
            c.patch("plaster", o, way, Z * KERB, tint, 9)
            c.patch("plaster", Vector((min(x, x + side * 0.17), y, KERB + 0.004)), X * 0.17, Y * (d - 0.02), tint, 9)
        # The end of the pavement at the crossing.
        o, way = (Vector((b, far, 0)), X * (a - b))
        c.patch("plaster", o, way, Z * KERB, "a9a298", 9)
    c.patch("sidewalk", Vector((-3.0, 20.5, KERB)), X * 50, Y * 1.9, "c08a78", 1.5)
    c.patch("plaster", Vector((-3.0, 20.5, 0)), X * 50, Z * KERB, "a9a298", 3)
    c.patch("sidewalk", Vector((-46, 20.5, KERB)), X * 37.6, Y * 1.9, "c08a78", 1.5)
    c.patch("plaster", Vector((-46, 20.5, 0)), X * 37.6, Z * KERB, "a9a298", 3)
    for x in (-3.0,):
        c.patch("plaster", Vector((x, 66, 0)), Y * -45.5, Z * KERB, "a9a298", 9)
        c.patch("sidewalk", Vector((x, 20.5, KERB)), X * 1.0, Y * 45.5, "c08a78", 3)
    # Papers and dry leaves in the gutter.
    for _ in range(26):
        side = rng.choice((-1, 1))
        p, s, a = Vector((side * rng.uniform(ROAD - 0.35, ROAD - 0.04), rng.uniform(-9, 12), 0.01)), rng.uniform(0.02, 0.06), rng.uniform(0, 3)
        u, v = Vector((math.cos(a), math.sin(a), 0.1)) * s, Vector((-math.sin(a), math.cos(a), 0.15)) * s * 0.7
        c.poly("paint", [p - u - v, p + u - v, p + u + v, p - u + v], [(0, 0)] * 4, rng.choice(["e7e2d6", "b98d55", "d9d2c0", "8c6b3d"]))


def left_side(c):
    """The blue garage of the mechanic, under a tall white house, then a house with closed balconies."""
    y0, w, base = -9.0, 14.6, 4.3
    f = Frame(c, (-FACE, y0, KERB), Y)
    goal, half = -y0, 12.2
    holes = [Rect(goal, GOAL_W / 2, 0, GOAL_H), Rect(half, 0.95, 0, GOAL_H), Rect(3.2, 0.5, 0, 2.2)]
    f.wall("plaster", 0, w, 0, base, WHITE, holes, 0.0, 1.2)
    dado(f, w, holes)
    blue, frame = "3f8c9a", "3f7f8d"
    roller(f, goal, GOAL_W, GOAL_H, blue, frame)
    roller(f, half, 1.9, GOAL_H, blue, frame, open_to=1.95)
    workshop(f, half - 0.95, half + 0.95, GOAL_H)
    canopy(f, 6.6, 14.1, 3.55, 1.15)
    # A green street door.
    doorway(f, 3.2, 1.0, 2.2, "4d6b52")
    kinds = {0: ["belly", "cage", None, "cage", "belly", "cage"], 1: ["cage", "blind", None, "balcony", None, "cage"], 2: ["blind", "cage", None, "cage", "blind", "plain"]}
    high = upstairs(f, w, base, 3, WHITE, 6, lambda k, b: kinds[k][b])
    wires(f, w, 4.55)
    sides(f, w, high, 9, "ddd4c1")
    # Second house, a little forward, with closed balconies one above the other.
    y1, w1 = y0 + w, 8.0
    g = Frame(c, (-FACE, y1, KERB), Y)
    holes = [Rect(1.0, 0.55, 0, 2.3), Rect(3.6, 0.55, 1.1, 2.6), Rect(5.2, 0.55, 1.1, 2.6), Rect(6.9, 0.55, 1.1, 2.6)]
    g.wall("plaster", 0, w1, 0, 3.6, CREAM, holes, 0.0, 1.6)
    dado(g, w1, holes[:1], 1.05)
    doorway(g, 1.0, 1.1, 2.3, "6b4a34")
    for h in holes[1:]:
        C.pane(g, h.cx, 1.1, 1.1, 2.6, 0.16)
        cage(g, h.cx, 1.2, 1.05, 2.65, 0.1)
    plan = {0: ["loggia", None, "cage"], 1: ["loggia", None, "cage"], 2: ["balcony", None, "blind"]}
    high = upstairs(g, w1, 3.6, 3, CREAM, 3, lambda k, b: plan[k][b])
    g.box("plaster", 0, w1, 3.42, 3.62, 0, 0.3, "e8e0cf", 3, True)
    wires(g, w1, 3.0, 2)
    sides(g, w1, high, 9, "ddd0b4")
    # Its end wall on the crossing.
    e = Frame(c, (-FACE, y1 + w1, KERB), -X)
    return f


def right_side(c):
    """Low garages with a concrete canopy: a red shutter, a cream one, and the terrace of a neighbour above."""
    y1, w, base = 10.6, 19.6, 4.0
    f = Frame(c, (FACE, y1, KERB), -Y)
    goal = y1
    holes = [Rect(goal, GOAL_W / 2, 0, GOAL_H), Rect(goal + 4.6, 1.9, 0, GOAL_H), Rect(goal - 4.4, 1.2, 0, 2.5), Rect(goal - 8.0, 0.5, 0, 2.2)]
    f.wall("plaster", 0, w, 0, base, CREAM, holes, 0.0, 1.2)
    dado(f, w, holes, 1.3, "8f3a30")
    roller(f, goal, GOAL_W, GOAL_H, "a83a32", "93342c")
    roller(f, goal + 4.6, 3.8, GOAL_H, "d8c79b", "a58a62")
    roller(f, goal - 4.4, 2.4, 2.5, "7d8d86", "8c8272")
    doorway(f, goal - 8.0, 1.0, 2.2, "5a4030")
    canopy(f, 3.6, w, 3.42, 1.2, "b5ab99", "a39a88")
    f.box("plaster", -0.05, w, base, base + 0.75, -0.24, 0.05, "e2d7c0", 1.6, True)
    wires(f, w, 3.95, 3)
    sides(f, w, base + 0.4, 9, "ddcfb0")
    # A house set back behind the terrace.
    g = Frame(c, (FACE + 3.4, 1.6, KERB), -Y)
    upstairs(g, 10.2, base, 2, PINK, 4, lambda k, b: ("cage", "blind", "cage", "plain")[(b + k) % 4])
    P.closed_sides(g, 10.2, base, base + 6.8, 6, "c99a86")
    for u in (2.0, 6.4):
        C.dish(c, f.at(u, base + 0.4, -1.4), -2.0)
    cable(c, f.at(1.2, base + 2.0, -0.6), f.at(7.0, base + 2.0, -0.6), 0.1, "d8d8d8", 0.008, 6)
    C.clothes(Frame(c, f.at(0, 0, -0.6), f.u), 1.4, 6.8, base + 2.0, 0.0, rng)
    for u in (1.2, 7.0):
        cylinder(c, f.at(u, base, -0.6), 0.03, 0.03, 2.1, "8f8a7e", 6, "metal")
    return f


def corner(c):
    """The building on the corner, cut at an angle, with the grocer's shop below."""
    y, cut = 22.4, 2.6
    base, floors, storey = 3.9, 3, 3.0
    side = Frame(c, (-2.0, 40.0, KERB), -Y)
    slant_u = Vector((cut, -cut, 0)).normalized()
    slant = Frame(c, (-2.0, y + cut, KERB), slant_u)
    front = Frame(c, (-2.0 + cut, y, KERB), X)
    length, wide = cut * math.sqrt(2), 11.4
    side.wall("plaster", 0, 40 - y - cut, 0, base, SAND, (), 0.0, 3)
    dado(side, 40 - y - cut, [], 1.2)
    upstairs(side, 40 - y - cut, base, floors, SAND, 5, lambda k, b: ("cage", "blind", "cage", "plain", "cage")[(b + k) % 5], storey)
    door = Rect(length / 2, 0.6, 0, 2.4)
    slant.wall("plaster", 0, length, 0, base, WHITE, [door], 0.0, 3)
    doorway(slant, length / 2, 1.2, 2.4, "4a3428")
    upstairs(slant, length, base, floors, WHITE, 1, lambda k, b: "loggia" if k < 2 else "balcony", storey)
    shop, second, garage = Rect(2.3, 1.7, 0, 3.0), Rect(6.4, 1.6, 0, 3.0), Rect(9.8, 1.1, 0, 2.7)
    front.wall("plaster", 0, wide, 0, base, WHITE, [shop, second, garage], 0.0, 2)
    dado(front, wide, [shop, second, garage], 1.1)
    C.grocery(front, 0.6, 4.0, rng)
    C.grocery(front, 4.8, 8.0, rng)
    roller(front, 9.8, 2.2, 2.7, "8d9a94", "9a8f7c")
    # Racks of crisps and gas bottles outside.
    packs = ["d8372a", "e8b52c", "2f7fb8", "3d9b56", "e06a28", "8d3f8f"]
    for u in (0.1, 4.15, 8.1):
        for k in range(5):
            for i in range(3):
                front.box("paint", u + 0.02 + i * 0.17, u + 0.17 + i * 0.17, 0.12 + 0.32 * k, 0.37 + 0.32 * k, 0.12, 0.3, packs[(i + k * 2 + int(u * 3)) % 6])
        for s in (u, u + 0.52):
            front.box("metal", s, s + 0.02, 0, 1.8, 0.1, 0.34, "77736c")
    for i in range(6):
        cylinder(c, front.at(8.75 + 0.0, 0, 0.3) + Vector((0, -0.32 * i * 0.0, 0)) + X * (0.0 + 0.3 * (i % 3)) - Y * 0.3 * (i // 3), 0.13, 0.13, 0.5, "4d7fa8", 10, "metal")
    plan = {0: ["loggia", None, "plain", "blind"], 1: ["balcony", None, "balcony", "blind"], 2: ["plain", "blind", None, "blind"]}
    high = upstairs(front, wide, base, floors, WHITE, 4, lambda k, b: plan[k][b], storey)
    front.box("plaster", 0, wide, base - 0.16, base + 0.04, 0, 0.32, "e8e0cf", 3, True)
    wires(front, wide, 3.5, 2)
    # Rooms on the roof, painted brick red.
    r = Frame(c, (5.0, y + 3.0, KERB), X)
    r.wall("plaster", 0, 7.0, high, high + 2.7, "b9564a", [Rect(3.0, 0.6, high + 0.9, high + 1.9)], 0, 3)
    C.pane(r, 3.0, 1.2, high + 0.9, high + 1.9)
    r.box("plaster", 0, 7.0, high + 2.7, high + 3.1, -4, 0.1, "c26a5c", 6, True)
    P.closed_sides(r, 7.0, high, high + 3.0, 4, "a94c41")
    for i in range(4):
        C.dish(c, r.at(0.8 + i * 1.5, high + 2.9, -0.8), -1.8 - 0.2 * i)
    e = Frame(c, (-2.0 + cut + wide, y, KERB), Y)
    e.wall("plaster", 0, 14, 0, high + 0.8, "ddd4c1", (), 0.0, 4)


def around(c):
    """Houses of the crossing and of the street that goes on."""
    # The side street, on its left: narrow houses of different heights.
    y = 20.6
    for w, floors, tint, k in ((7.0, 3, SAND, 0), (6.5, 4, WHITE, 1), (7.5, 3, PINK, 2), (7.0, 4, CREAM, 3), (8.0, 3, WHITE, 0), (8.0, 4, SAND, 1)):
        f = Frame(c, (-8.8, y, KERB), Y)
        door = Rect(w * 0.3, 0.6, 0, 2.3)
        shut = Rect(w * 0.7, 1.0, 0, 2.5)
        f.wall("plaster", 0, w, 0, 3.7, tint, [door, shut], 0.0, 3)
        doorway(f, door.cx, 1.2, 2.3, "5a4030")
        doorway(f, shut.cx, 2.0, 2.5, rng.choice(["7f95a3", "a5a79f", "8a5a50"]), mat="shutter")
        dado(f, w, [door, shut], 1.2, ["8d867b", "9a4238", "5f7f8f", "8d867b"][k])
        high = upstairs(f, w, 3.7, floors, tint, 3, lambda i, b, k=k: ("cage", "blind", "balcony", "cage", "plain")[(b * 2 + i + k) % 5])
        sides(f, w, high, 8, "d9cdb4")
        front = Frame(c, (-8.8 - 8, y, KERB), X)
        if k == 0 and y < 21:
            front.wall("plaster", 0, 8, 0, high, tint, (), 0, 3)
            dado(front, 8, [], 1.2)
        y += w
    # Closes the far end of that street.
    f = Frame(c, (-9.5, 66, KERB), X)
    f.wall("plaster", 0, 9, 0, 3.7, CREAM, (), 0, 3)
    upstairs(f, 9.0, 3.7, 3, CREAM, 3, lambda k, b: ("cage", "balcony", "blind")[(b + k) % 3])
    # The far side of the crossing, right of the corner building and far left.
    x = 12.6
    for w, floors, tint in ((9.0, 3, SAND), (8.0, 4, WHITE), (9.0, 2, PINK)):
        f = Frame(c, (x, 22.4, KERB), X)
        gate = Rect(w * 0.35, 1.3, 0, 2.7)
        f.wall("plaster", 0, w, 0, 3.7, tint, [gate], 0.0, 3)
        doorway(f, gate.cx, 2.6, 2.7, rng.choice(["7f95a3", "a5a79f"]), mat="shutter")
        dado(f, w, [gate], 1.2)
        high = upstairs(f, w, 3.7, floors, tint, 3, lambda k, b: ("blind", "balcony", "cage")[(b + k) % 3])
        sides(f, w, high, 8, "d9cdb4")
        x += w
    x = -16.8
    for w, floors, tint in ((9.0, 3, CREAM), (9.0, 4, WHITE)):
        f = Frame(c, (x - w, 22.4, KERB), X)
        f.wall("plaster", 0, w, 0, 3.7, tint, (), 0.0, 3)
        dado(f, w, [], 1.2)
        upstairs(f, w, 3.7, floors, tint, 3, lambda k, b: ("cage", "blind", "plain")[(b + k) % 3])
        x -= w
    # Behind the low garages, on the right: a taller house closes the sky a little.
    f = Frame(c, (FACE + 9.4, 9.0, KERB), -Y)
    upstairs(f, 16.0, 4.0, 4, WHITE, 6, lambda k, b: ("blind", "cage", "plain", "cage")[(b + 2 * k) % 4])
    P.closed_sides(f, 16.0, 4.0, 16.8, 6, "e0d6c2")
    # The end of the street behind the camera, for the reflections and the title.
    f = Frame(c, (6.0, -14.0, KERB), -X)
    f.wall("plaster", 0, 12, 0, 3.7, SAND, (), 0, 3)
    dado(f, 12, [], 1.2)
    upstairs(f, 12, 3.7, 3, SAND, 4, lambda k, b: ("cage", "balcony", "blind", "cage")[(b + k) % 4])
    # Wires across the street, on their pole.
    cylinder(c, Vector((4.6, 10.6, KERB)), 0.11, 0.08, 7.2, "6f655a", 8, "wood")
    for a, b, sag in (((4.6, 10.6, 7.0), (-FACE, 6.5, 6.2), 0.5), ((4.6, 10.6, 7.1), (0.6, 22.4, 6.6), 0.6), ((4.6, 10.6, 6.9), (FACE, 4.0, 4.6), 0.35), ((-FACE, 11.5, 6.4), (-0.6, 24.0, 7.2), 0.7), ((4.6, 10.6, 7.05), (12.0, 22.4, 7.0), 0.6)):
        cable(c, Vector(a), Vector(b), sag, "1f1d1b", 0.014, 14)


def clutter(c):
    """Beside the goals, never in front of them."""
    k = KERB
    tyre(c, (-4.45, 2.55, k))
    tyre(c, (-4.42, 2.5, k + 0.2))
    tyre(c, (-4.86, 4.75, k), (-1, 0, 0))
    tyre(c, (-4.86, 5.5, k), (-1, 0.1, 0), 0.30)
    tyre(c, (4.84, 2.45, k), (1, 0, 0), 0.34)
    tyre(c, (4.80, -2.35, k), (1, 0.05, 0), 0.36, 0.23)
    tyre(c, (4.55, -7.0, k))
    for x, y, z, name, turn, tint in ((-3.55, 3.6, k, "plastic_crate_02", 8, "ffffff"), (-3.55, 3.6, k + 0.29, "plastic_crate_01", 14, "ffffff"), (3.65, 3.4, k, "plastic_crate_01", -12, "ffffff"),
                                      (3.75, -3.5, k, "plastic_crate_02", 20, "ffffff"), (-3.7, -3.4, k, "plastic_crate_01", 5, "ffffff")):
        c.thing(name, (x, y, z), turn, 1.0, True, tint=tint)
    c.thing("wooden_bucket_01", (-4.6, 3.35, k), 30, 1.0)
    c.thing("cardboard_box_01", (4.75, 5.4, k), 30, 1.0)
    c.thing("trashbag", (4.7, 7.6, k), 10, 1.0)
    c.thing("trashbag", (4.5, 8.1, k), 80, 0.8)
    # The tools of the mechanic: jack stands and a trolley jack.
    for y in (3.9, 4.25):
        for a in range(3):
            t = a * 2.094 + y
            cable(c, Vector((-4.3 + 0.13 * math.cos(t), y + 0.13 * math.sin(t), k)), Vector((-4.3, y, k + 0.26)), 0, "b0231d", 0.014, 1)
        cylinder(c, Vector((-4.3, y, k + 0.2)), 0.025, 0.025, 0.16, "8e9499", 6, "metal")
    plants = ((4.75, 8.9), (-4.8, 8.4), (-4.8, 9.1))
    for x, y in plants:
        kit.plant(c, Vector((x, y, k)), 0.62)


def street(wider=0.0):
    """`wider`: the street of two against two, each pavement and its houses further away."""
    global ROAD, FACE
    rng.seed(12)
    c, narrow = Chunk(), (ROAD, FACE)
    ROAD, FACE = ROAD + wider, FACE + wider
    ground(c)
    ROAD, FACE = narrow
    laid = len(c.verts)
    left_side(c)
    right_side(c)
    corner(c)
    around(c)
    clutter(c)
    # The same rule as MassaConfig.widened: the far crossing stays as it is.
    for i in range(laid, len(c.verts)):
        v = Vector(c.verts[i])
        t = min(1.0, max(0.0, (v.y - 14.0) / 6.0))
        v.x += max(-1.0, min(1.0, v.x / ROAD)) * wider * (1 - t * t * (3 - 2 * t))
        c.verts[i] = v
    return c


if __name__ == "__main__":
    made = street()
    for face, mat in zip(made.faces, made.mats):
        if any(abs(made.verts[i].x) < 2.4 and -6 < made.verts[i].y < 13 and 0.15 < made.verts[i].z < 3 for i in face):
            print("LOOSE", mat, [tuple(round(k, 1) for k in made.verts[i]) for i in face][:4])
    kit.export("street", made, OUT)
    # The same number is in massa_config.gd: road_wider.
    kit.export("street_wide", street(1.5), OUT)
