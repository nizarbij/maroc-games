"""Models one babouche of Fes: pointed toe, heel folded flat, stitched seams, gold thread.

blender -b --factory-startup -P build_babouche.py -- <project folder> [preview folder]
Two models: `babouche`, empty, thrown and found in the street, and `babouche_worn`, which
closes around the foot of Simo so that no skin shows when he runs.
Toe points forwards (+y in Blender, -z in Godot). About 0.34 m long: slightly
oversized, so it stays readable when thrown.
"""
import math
import pathlib
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = pathlib.Path(ARGS[0]) / "props/babouche"
LEATHER, SOLE, LINING, THREAD = range(4)
HEEL, TOE = -0.150, 0.190
AROUND, ALONG = 20, 22
verts, faces, mats = [], [], []


def blend(points, t):
    """Smooth curve through (position, value) pairs."""
    for (a, va), (b, vb) in zip(points, points[1:]):
        if t <= b:
            s = max(0.0, min(1.0, (t - a) / (b - a)))
            s = s * s * (3 - 2 * s)
            return va + (vb - va) * s
    return points[-1][1]


def half_width(y):
    if y < HEEL + 0.045:                     # round heel
        s = (HEEL + 0.045 - y) / 0.045
        return 0.048 * math.sqrt(max(0.0, 1 - s * s)) + 0.0005
    if y > 0.075:                            # long pointed toe
        s = (y - 0.075) / (TOE - 0.075)
        return 0.0560 * (1 - s ** 1.75) ** 0.95 * (1 - 0.06 * math.sin(s * math.pi)) + 0.0012
    return blend([(HEEL + 0.045, 0.048), (-0.03, 0.0465), (0.05, 0.0563), (0.075, 0.0560)], y)


def floor(y):
    """The tip of the sole turns up."""
    return 0.030 * max(0.0, (y - 0.10) / (TOE - 0.10)) ** 2.0


def height(y):
    return blend([(HEEL, 0.026), (-0.08, 0.034), (-0.01, 0.060), (0.03, 0.066), (0.09, 0.046), (0.15, 0.024), (TOE, 0.006)], y)


def throat(angle):
    """Where the upper starts: far back at the sides, over the instep in the middle."""
    return HEEL + 0.028 + 0.165 * math.sin(angle) ** 1.35


def upper(u, angle, inwards=0.0):
    y = throat(angle) + (TOE - 0.002 - throat(angle)) * u
    w, h = half_width(y) - inwards, height(y) - inwards
    c, s = math.cos(angle), math.sin(angle)
    x = w * math.copysign(abs(c) ** 0.86, c)
    return (x, y, floor(y) + 0.012 + max(0.0005, h) * abs(s) ** 0.80)


def grid(rows, mat, closed=False, flip=False):
    start, n = len(verts), len(rows[0])
    for row in rows:
        verts.extend(row)
    for i in range(len(rows) - 1):
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            f = (start + i * n + j, start + i * n + k, start + (i + 1) * n + k, start + (i + 1) * n + j)
            faces.append(f[::-1] if flip else f)
            mats.append(mat)


def tube(points, radius, mat, sides=6):
    rows = []
    for i, p in enumerate(points):
        a, b = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        d = [b[k] - a[k] for k in range(3)]
        size = math.sqrt(sum(v * v for v in d)) or 1.0
        d = [v / size for v in d]
        side = (d[1], -d[0], 0.0) if abs(d[2]) < 0.95 else (1.0, 0.0, 0.0)
        m = math.sqrt(sum(v * v for v in side)) or 1.0
        side = [v / m for v in side]
        up = (d[1] * side[2] - d[2] * side[1], d[2] * side[0] - d[0] * side[2], d[0] * side[1] - d[1] * side[0])
        rows.append([tuple(p[k] + radius * (math.cos(t) * side[k] + math.sin(t) * up[k]) for k in range(3))
                     for t in (2 * math.pi * q / sides for q in range(sides))])
    grid(rows, mat, closed=True)


def empty_upper():
    global angles, steps
    # The upper, its lining, and a rolled edge around the opening.
    angles = [math.pi * j / AROUND for j in range(AROUND + 1)]
    steps = [(i / ALONG) ** 0.9 for i in range(ALONG + 1)]
    grid([[upper(u, a) for a in angles] for u in steps], LEATHER, flip=True)
    grid([[upper(u, a, 0.0032) for a in angles] for u in steps], LINING)
    tube([upper(0.0, a, 0.0014) for a in angles], 0.0032, LEATHER)
    tube([upper(0.035, a, -0.0004) for a in angles[1:-1]], 0.0010, THREAD, 4)


def sole():
    # The sole: a rounded slab, wider than the upper, with its welt.
    outline = []
    for i in range(45):
        outline.append(HEEL + (TOE - HEEL) * (0.5 - 0.5 * math.cos(math.pi * i / 44)))
    profile = [(-0.0040, 0.0), (0.0025, 0.0015), (0.0040, 0.0060), (0.0025, 0.0110), (-0.0020, 0.0130)]
    ring = [(1, y) for y in outline] + [(-1, y) for y in reversed(outline[1:-1])]
    rows = []
    for spread, z in profile:
        rows.append([(side * max(0.0006, half_width(y) + spread), y + (spread if y > 0.1 else -spread) * (abs(y - 0.02) > 0.16), floor(y) + z) for side, y in ring])
    grid(rows, SOLE, closed=True)
    start = len(verts)
    verts.extend(rows[0])
    count = len(outline)
    for i in range(count - 1):                    # underside
        left = lambda k: start + (k if k in (0, count - 1) else len(ring) - k)
        faces.append((left(i), left(i + 1), start + i + 1, start + i))
        mats.append(SOLE)


def insole():
    # The insole, and the heel of the upper trodden flat on it as everybody wears them.
    inside = [HEEL + 0.004 + (TOE - HEEL - 0.02) * i / 20 for i in range(21)]
    grid([[(half_width(y) * 0.97 * k / 3, y, floor(y) + 0.0135) for k in range(-3, 4)] for y in inside], LINING, flip=False)
    flap = []
    for i in range(9):
        t = i / 8
        y = HEEL + 0.006 + 0.062 * t
        w = (half_width(y) * 0.95) * (1 - 0.35 * t ** 3)
        flap.append([(w * k / 5, y - 0.010 * (k / 5) ** 2 * t, 0.0165 + 0.0055 * math.sin(math.pi * min(1, t * 1.15 + 0.1)) * (1 - 0.4 * (k / 5) ** 2)) for k in range(-5, 6)])
    grid(flap, LEATHER)
    tube([p for p in flap[-1]], 0.0022, LEATHER)


def embroidery():
    # Gold thread: a seam down the middle, and a small palmette on the instep.
    tube([upper(0.40 + 0.56 * i / 14, math.pi / 2, -0.0006) for i in range(15)], 0.0011, THREAD, 4)
    for side in (-1, 1):
        for size, at in ((1.0, 0.12), (0.62, 0.20)):
            petal = []
            for i in range(15):
                t = i / 14
                petal.append(upper(at + 0.30 * size * t, math.pi / 2 + side * 0.72 * size * math.sin(math.pi * t) ** 0.8, -0.0006))
            tube(petal, 0.0011, THREAD, 4)
        curl = []
        for i in range(16):
            t = i / 15
            r = 0.055 * (1 - 0.8 * t)
            curl.append(upper(0.46 + r * math.cos(t * 7), math.pi / 2 + side * (0.42 + 5.5 * r * math.sin(t * 7)), -0.0006))
        tube(curl, 0.0010, THREAD, 4)


ANKLE = -0.058                                # the leg goes in here


def medallion(leather):
    """A diamond of gold thread on the instep, with scrolls inside, sewn on the leather."""
    middle, long, wide = 0.052, 0.050, 0.034

    def sew(points, radius):
        line = []
        for u, v in points:
            hit = leather.ray_cast(Vector((u * wide, middle + v * long, 0.3)), Vector((0, 0, -1)))[0]
            if hit:
                line.append((hit.x, hit.y, hit.z + 0.0007))
        tube(line, radius, THREAD, 4)

    corners = [(0, 1), (1, 0), (0, -1), (-1, 0), (0, 1)]
    for size, radius in ((1.0, 0.0013), (0.84, 0.0008)):
        edge = []
        for (ax, ay), (bx, by) in zip(corners, corners[1:]):
            for i in range(10):
                t = i / 10
                # Small waves along the sides.
                push = 1 + 0.07 * math.sin(t * math.pi * 4)
                edge.append(((ax + (bx - ax) * t) * size * push, (ay + (by - ay) * t) * size * push))
        sew(edge + [edge[0]], radius)
    for side in (-1, 1):
        for end in (-1, 1):
            curl = []
            for i in range(20):
                t = i / 19
                r = 0.21 * (1 - 0.75 * t)
                curl.append((side * (0.27 + r * math.cos(t * 8)), end * (0.27 + r * math.sin(t * 8))))
            sew(curl, 0.0009)
    sew([(0.13 * math.cos(2 * math.pi * i / 12), 0.10 * math.sin(2 * math.pi * i / 12)) for i in range(13)], 0.0011)
    for end in (-1, 1):
        sew([(0, end * (0.14 + 0.60 * i / 8)) for i in range(9)], 0.0009)
        sew([(end * (0.17 + 0.55 * i / 8), 0) for i in range(9)], 0.0009)


def worn_upper():
    """From every point of the sole up to a rim that hides under the trousers."""
    edge = []
    for i in range(45):
        y = HEEL + (TOE - HEEL) * (0.5 - 0.5 * math.cos(math.pi * i / 44))
        edge.append((half_width(y), y))
    loop = edge + [(-x, y) for x, y in reversed(edge[1:-1])]

    def at(t, x, y, out=0.0):
        turn = math.atan2(x, y - ANKLE)
        front = max(0.0, math.cos(turn))
        rim = (0.043 * math.sin(turn), ANKLE + 0.052 * math.cos(turn), 0.062 + 0.030 * front ** 1.5)
        toe = max(0.0, min(1.0, (math.cos(turn) - 0.80) / 0.20)) ** 2
        rise = (1 - toe) * math.sin(t * math.pi / 2) ** 0.72 + toe * t ** 1.45
        across = t ** (1.9 - 0.8 * toe)
        base = floor(y) * (1 - t) + 0.012
        return (x + (rim[0] - x) * across, y + (rim[1] - y) * across, base + (rim[2] - 0.012) * rise + out)

    rows = [[at(t / 14, x, y) for x, y in loop] for t in range(15)]
    grid(rows, LEATHER, closed=True, flip=False)
    medallion(BVHTree.FromPolygons(verts, faces))
    grid([[(x * 0.93, ANKLE + (y - ANKLE) * 0.93, z - 0.012 * n) for x, y, z in rows[-1]] for n in (0, 1)], LINING, closed=True)
    tube(rows[-1] + [rows[-1][0]], 0.0030, LEATHER)
    tube([at(0.90, x, y, 0.0008) for x, y in loop] + [at(0.90, *loop[0], 0.0008)], 0.0010, THREAD, 4)
    tube([at(0.06 + 0.60 * i / 14, 0.0, TOE, 0.0008) for i in range(15)], 0.0011, THREAD, 4)


def build(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for material in ("babouche_leather", "babouche_sole", "babouche_lining", "babouche_thread"):
        mesh.materials.append(bpy.data.materials.new(material))
    for polygon, mat in zip(mesh.polygons, mats):
        polygon.material_index = mat
        polygon.use_smooth = True
    layer = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:                       # leather grain at real size, seen from above and the side
        x, y, z = mesh.vertices[loop.vertex_index].co
        layer.data[loop.index].uv = ((x + z * (1 if x > 0 else -1)) * 9, y * 9)
    mesh.validate()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"{name}.glb"), export_format="GLB", export_yup=True)
    print("BUILT", name, sum(len(f) - 2 for f in faces), "triangles")
    for old in (verts, faces, mats):
        old.clear()


empty_upper()
sole()
insole()
embroidery()
build("babouche")
HEEL = -0.132
worn_upper()
sole()
build("babouche_worn")
