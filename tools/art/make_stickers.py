"""The stickers of the fifth round: twelve invented creatures of the derb, and three gum wrappers.

blender -b --factory-startup -P make_stickers.py -- <project folder> <work folder> [cell ...]

Every creature is built from a few round shapes and drawn by EEVEE; no brand, no known character.
Cells 0 to 11 are the creatures, 12 to 14 the backs (plain, silver, gold). Then
make_sticker_sheet.py joins them.
"""
import math
import pathlib
import random
import sys

import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
WORK = pathlib.Path(ARGS[1])
WORK.mkdir(parents=True, exist_ok=True)
ONLY = [int(a) for a in ARGS[2:]]
SIZE = 512
SAMPLES = 24


def material(name, colour, rough=0.45, glow=0.0, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if glow:
        b.inputs["Emission Color"].default_value = (*colour, 1)
        b.inputs["Emission Strength"].default_value = glow
    return m


INK = (0.012, 0.010, 0.014)


class Beast:
    """Shapes are given in a frame where x is right, y towards the back, z up, about 2 units tall."""

    def __init__(self):
        self.colours = {}
        self.ink = material("ink", INK, 1.0)
        self.ink.use_backface_culling = True

    def paint(self, colour, rough=0.45, glow=0.0, metal=0.0):
        key = (colour, rough, glow, metal)
        if key not in self.colours:
            self.colours[key] = material("m%d" % len(self.colours), colour, rough, glow, metal)
        return self.colours[key]

    def _done(self, colour, line, **k):
        o = bpy.context.object
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.materials.append(self.paint(colour, **k))
        if line:
            # A drawn outline: the same shape a little larger, seen from inside only.
            o.data.materials.append(self.ink)
            s = o.modifiers.new("line", "SOLIDIFY")
            s.thickness, s.offset, s.use_flip_normals, s.material_offset, s.use_rim = line / max(o.scale), 1, True, 1, False
        return o

    def ball(self, at, r, colour, turn=(0, 0, 0), line=0.028, **k):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, location=at, rotation=[math.radians(a) for a in turn])
        o = bpy.context.object
        o.scale = r if isinstance(r, tuple) else (r, r, r)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        return self._done(colour, line, **k)

    def cone(self, at, to, r, colour, tip=0.0, line=0.028, **k):
        a, b = Vector(at), Vector(to)
        bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=r, radius2=tip, depth=(b - a).length, location=(a + b) / 2, rotation=(b - a).to_track_quat("Z", "Y").to_euler())
        o = self._done(colour, line, **k)
        bevel = o.modifiers.new("soft", "BEVEL")
        bevel.width, bevel.segments = min(0.06, r * 0.4), 4
        o.modifiers.move(1, 0) if line else None
        return o

    def rope(self, points, r, colour, line=0.028, thin=False, **k):
        curve = bpy.data.curves.new("rope", "CURVE")
        curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.use_fill_caps = "3D", r, 8, True
        s = curve.splines.new("NURBS")
        s.points.add(len(points) - 1)
        for i, (p, q) in enumerate(zip(s.points, points)):
            p.co = (*q, 1)
            p.radius = 1 - 0.85 * i / (len(points) - 1) if thin else 1
        s.use_endpoint_u, s.order_u = True, 4
        o = bpy.data.objects.new("rope", curve)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.object.convert(target="MESH")
        return self._done(colour, line, **k)

    def eyes(self, y, z, apart, r, iris=(0.02, 0.02, 0.03), angry=0.0, white=(1, 1, 1)):
        for s in (-1, 1):
            self.ball((s * apart, y, z), (r, r * 0.6, r * 1.15), white, line=0.022, rough=0.2)
            self.ball((s * apart * 0.92, y - r * 0.45, z - r * 0.05), (r * 0.58, r * 0.3, r * 0.72), iris, line=0, rough=0.1)
            self.ball((s * apart * 0.92 + r * 0.2, y - r * 0.75, z + r * 0.32), r * 0.2, (1, 1, 1), line=0, glow=2.0)
            if angry:
                self.rope([(s * (apart - r * 0.9), y - r * 0.8, z + r * (1.15 - angry)), (s * apart, y - r * 0.9, z + r * 1.25), (s * (apart + r * 1.0), y - r * 0.5, z + r * (1.2 + angry))], r * 0.22, INK, line=0, rough=1)

    def smile(self, y, z, w, open_to=0.0, teeth=False):
        if open_to:
            self.ball((0, y, z), (w, 0.07, open_to), (0.25, 0.02, 0.03), line=0.02)
            self.ball((0, y - 0.045, z - open_to * 0.45), (w * 0.6, 0.05, open_to * 0.45), (0.85, 0.22, 0.25), line=0)
        else:
            self.rope([(-w, y + 0.04, z + 0.06), (-w * 0.5, y, z - 0.03), (w * 0.5, y, z - 0.03), (w, y + 0.04, z + 0.06)], 0.02, INK, line=0, rough=1)
        if teeth:
            for s in (-1, 1):
                self.cone((s * w * 0.55, y - 0.05, z + open_to * 0.55), (s * w * 0.5, y - 0.09, z - 0.1), 0.05, (1, 0.98, 0.9), line=0.012)


# --- The creatures -----------------------------------------------------------------------

def hedgehog(b):
    random.seed(1)
    for i in range(120):
        a, t = i * 2.39996, i / 119
        d = Vector((math.sin(t * 2.2 + 0.25) * math.cos(a), 0.32 + 0.5 * math.sin(t * 2.2 + 0.25) * abs(math.sin(a)), math.cos(t * 2.2 + 0.25)))
        o = Vector((0, 0.15, 0.95))
        b.cone(o + d * 0.62, o + d * 1.22, 0.11, (0.55, 0.16, 0.06) if i % 3 else (0.95, 0.65, 0.15), line=0.02)
    b.ball((0, 0, 0.85), (0.78, 0.66, 0.74), (0.95, 0.76, 0.48))
    b.cone((0, -0.5, 0.75), (0, -1.0, 0.72), 0.24, (0.95, 0.76, 0.48), 0.06)
    b.ball((0, -1.02, 0.74), 0.09, INK, line=0, rough=0.2)
    b.eyes(-0.56, 1.02, 0.29, 0.19, angry=0.35)
    for s in (-1, 1):
        b.ball((s * 0.42, -0.2, 0.12), (0.24, 0.34, 0.14), (0.80, 0.45, 0.2))
        b.ball((s * 0.76, -0.35, 0.68), (0.13, 0.15, 0.24), (0.95, 0.76, 0.48), (0, s * -40, 0))


def donkey(b):
    g, l = (0.42, 0.45, 0.62), (0.92, 0.88, 0.82)
    b.ball((0, 0.2, 0.55), (0.55, 0.6, 0.55), g)
    b.ball((0, 0, 1.25), (0.52, 0.5, 0.6), g)
    b.ball((0, -0.38, 0.98), (0.42, 0.36, 0.33), l)
    for s in (-1, 1):
        b.ball((s * 0.52, 0.1, 2.0), (0.17, 0.12, 0.55), g, (0, s * 22, 0))
        b.ball((s * 0.51, 0.0, 1.98), (0.09, 0.08, 0.40), (0.95, 0.55, 0.6), (0, s * 22, 0), line=0)
        b.ball((s * 0.15, -0.72, 1.06), (0.05, 0.03, 0.07), INK, line=0)
        b.ball((s * 0.36, -0.15, 0.12), (0.2, 0.26, 0.15), (0.12, 0.10, 0.14))
    for i in range(5):
        b.cone((0, 0.05 + i * 0.12, 1.75 - i * 0.05), (0.05, -0.12 + i * 0.2, 2.2 - i * 0.1), 0.13, (0.12, 0.10, 0.2))
    b.eyes(-0.38, 1.42, 0.23, 0.19)
    b.smile(-0.7, 0.86, 0.2, 0.09)
    b.rope([(-0.5, -0.1, 0.72), (-0.2, -0.55, 0.60), (0.2, -0.55, 0.60), (0.5, -0.1, 0.72)], 0.07, (0.85, 0.10, 0.10))
    b.ball((0, -0.56, 0.52), 0.12, (1.0, 0.72, 0.1), metal=0.4, rough=0.25)


def cat(b):
    c, d = (0.98, 0.52, 0.10), (0.62, 0.22, 0.03)
    b.ball((0, 0.2, 0.55), (0.5, 0.55, 0.58), c)
    b.ball((0, -0.02, 1.32), (0.68, 0.55, 0.56), c)
    for s in (-1, 1):
        b.cone((s * 0.42, 0.05, 1.66), (s * 0.62, 0.05, 2.2), 0.26, c)
        b.cone((s * 0.42, -0.08, 1.7), (s * 0.58, -0.08, 2.05), 0.14, (0.98, 0.55, 0.55), line=0)
        b.ball((s * 0.3, -0.35, 0.14), (0.2, 0.26, 0.15), (1, 0.9, 0.75))
        for k in (-1, 0, 1):
            b.rope([(s * 0.35, -0.5, 1.16 + k * 0.05), (s * 0.7, -0.6, 1.17 + k * 0.10), (s * 1.0, -0.5, 1.15 + k * 0.17)], 0.015, INK, line=0)
        for k in range(2):
            b.rope([(s * 0.66, -0.1 - 0.1 * k, 1.35 + 0.18 * k), (s * 0.55, -0.34, 1.36 + 0.18 * k), (s * 0.44, -0.44, 1.37 + 0.17 * k)], 0.04, d, line=0, thin=True)
    b.ball((0, -0.5, 1.12), (0.27, 0.14, 0.19), (1, 0.93, 0.82), line=0.018)
    b.ball((0, -0.64, 1.21), (0.07, 0.05, 0.05), (0.9, 0.25, 0.3), line=0)
    b.eyes(-0.46, 1.42, 0.28, 0.19, iris=(0.02, 0.35, 0.10))
    b.rope([(0.35, 0.5, 0.3), (1.0, 0.6, 0.3), (1.1, 0.5, 1.0), (0.85, 0.4, 1.35)], 0.13, c, thin=False)
    b.ball((0.85, 0.4, 1.38), 0.17, (1, 0.93, 0.82))
    b.cone((0, 0.0, 1.82), (0, 0.05, 2.18), 0.26, (0.72, 0.03, 0.05), 0.20)
    b.rope([(0, 0.05, 2.18), (0.2, 0, 2.25), (0.34, -0.05, 2.0)], 0.03, INK, line=0)


def owl(b):
    v, w = (0.36, 0.16, 0.62), (0.80, 0.62, 0.95)
    b.ball((0, 0.1, 0.95), (0.74, 0.62, 0.92), v)
    b.ball((0, -0.16, 0.68), (0.5, 0.46, 0.55), w, line=0)
    for r in range(3):
        for i in range(4 - r % 2):
            x = (i - (3 - r % 2) / 2) * 0.23
            b.ball((x, -0.60 + abs(x) * 0.25, 0.86 - r * 0.2), (0.09, 0.05, 0.08), v, line=0)
    for s in (-1, 1):
        b.cone((s * 0.4, 0, 1.6), (s * 0.68, -0.05, 2.15), 0.2, v)
        b.ball((s * 0.29, -0.46, 1.36), (0.31, 0.18, 0.31), (0.98, 0.85, 0.35))
        b.ball((s * 0.82, 0.1, 0.9), (0.18, 0.36, 0.62), (0.24, 0.09, 0.45), (0, s * -16, 0))
        for k in (-1, 0, 1):
            b.ball((s * 0.3 + k * 0.1, -0.4, 0.05), (0.06, 0.14, 0.06), (1, 0.6, 0.1), line=0.015)
    b.eyes(-0.6, 1.37, 0.28, 0.19)
    b.cone((0, -0.6, 1.24), (0, -0.86, 1.06), 0.11, (1, 0.6, 0.1))


def rooster(b):
    c, r = (0.98, 0.93, 0.80), (0.90, 0.06, 0.06)
    for i, col in enumerate(((0.02, 0.42, 0.45), (0.95, 0.55, 0.05), (0.8, 0.1, 0.1), (0.02, 0.3, 0.55))):
        b.rope([(0.3, 0.5, 0.7), (0.8 + 0.1 * i, 0.6, 1.0 + 0.2 * i), (1.15 - 0.12 * i, 0.5, 1.3 + 0.22 * i), (1.25 - 0.25 * i, 0.4, 0.95 + 0.38 * i)], 0.14, col, thin=False)
    b.ball((0, 0.1, 0.75), (0.66, 0.66, 0.6), (0.92, 0.42, 0.06))
    b.ball((0, -0.12, 1.3), (0.46, 0.44, 0.52), c)
    for i in range(4):
        b.ball((0, -0.42 + 0.22 * i, 1.84 + 0.10 * math.sin(i * 1.1)), (0.1, 0.16, 0.22), r)
    b.cone((0, -0.45, 1.32), (0, -0.95, 1.22), 0.16, (1, 0.72, 0.1))
    for s in (-1, 1):
        b.ball((s * 0.1, -0.58, 1.02), (0.08, 0.07, 0.16), r)
        b.ball((s * 0.66, 0.05, 0.8), (0.15, 0.4, 0.34), (0.70, 0.20, 0.03), (0, s * -15, 0))
        b.cone((s * 0.25, 0, 0.3), (s * 0.28, -0.05, 0.0), 0.06, (1, 0.72, 0.1), 0.05)
        b.ball((s * 0.3, -0.15, 0.0), (0.18, 0.24, 0.06), (1, 0.72, 0.1))
    b.eyes(-0.46, 1.48, 0.22, 0.16, angry=0.4)


def camel(b):
    c, d = (0.88, 0.62, 0.30), (0.55, 0.30, 0.10)
    b.ball((0.15, 0.4, 0.72), (0.72, 0.6, 0.46), c)
    b.ball((0.35, 0.45, 1.18), (0.34, 0.34, 0.42), c)
    b.ball((0.35, 0.45, 1.5), (0.20, 0.2, 0.14), d, line=0.02)
    b.rope([(-0.35, 0.1, 0.75), (-0.62, -0.1, 0.9), (-0.55, -0.1, 1.4), (-0.35, -0.15, 1.75)], 0.2, c)
    b.ball((-0.3, -0.25, 1.8), (0.38, 0.38, 0.33), c)
    b.ball((-0.26, -0.58, 1.64), (0.28, 0.24, 0.2), (0.97, 0.80, 0.55))
    for s in (-1, 1):
        b.ball((-0.3 + s * 0.36, -0.1, 2.08), (0.08, 0.06, 0.15), c, (0, s * 30, 0))
        b.ball((-0.26 + s * 0.09, -0.80, 1.70), (0.035, 0.02, 0.045), INK, line=0)
        b.ball((-0.3 + s * 0.17, -0.55, 1.94), (0.14, 0.08, 0.15), (1, 1, 1), line=0.02)
        b.ball((-0.3 + s * 0.16, -0.62, 1.93), (0.07, 0.04, 0.09), INK, line=0)
        b.cone((0.2 + s * 0.42, 0.1, 0.5), (0.2 + s * 0.45, 0.0, 0.05), 0.15, c, 0.12)
        b.ball((0.2 + s * 0.45, -0.08, 0.05), (0.17, 0.22, 0.1), d)
    b.rope([(-0.46, -0.78, 1.57), (-0.28, -0.84, 1.51), (-0.06, -0.78, 1.60)], 0.018, INK, line=0)
    b.ball((0.35, 0.12, 1.1), (0.45, 0.3, 0.2), (0.80, 0.08, 0.10))
    for k in range(5):
        b.ball((0.0 + 0.17 * k, -0.12 + 0.05 * abs(k - 2), 0.92), 0.06, (1.0, 0.75, 0.1), line=0.012)


def scorpion(b):
    c, d = (0.10, 0.55, 0.42), (0.03, 0.30, 0.26)
    b.ball((0, 0.1, 0.55), (0.62, 0.7, 0.42), c)
    chain = [(0, 0.75, 0.62), (0, 1.0, 0.95), (0, 1.02, 1.35), (0, 0.85, 1.7), (0, 0.5, 1.95)]
    for i, p in enumerate(chain):
        b.ball(p, 0.27 - 0.02 * i, c if i % 2 else d)
    b.cone((0, 0.38, 2.0), (0, -0.12, 1.88), 0.17, (0.95, 0.35, 0.05))
    for s in (-1, 1):
        b.rope([(s * 0.45, -0.2, 0.6), (s * 0.95, -0.35, 0.7), (s * 0.95, -0.55, 1.0)], 0.1, d)
        b.ball((s * 0.95, -0.6, 1.2), (0.26, 0.2, 0.3), c)
        b.cone((s * 0.84, -0.62, 1.36), (s * 0.70, -0.66, 1.72), 0.12, c)
        b.cone((s * 1.08, -0.62, 1.36), (s * 1.12, -0.66, 1.74), 0.13, c)
        for k in range(3):
            b.rope([(s * 0.5, 0.0 + 0.25 * k, 0.45), (s * 0.95, 0.0 + 0.32 * k, 0.55), (s * 1.12, -0.05 + 0.36 * k, 0.05)], 0.06, d)
    b.eyes(-0.52, 0.72, 0.23, 0.19, iris=(0.6, 0.05, 0.02), angry=0.45)
    b.smile(-0.62, 0.42, 0.2, 0.08, True)


def teapot(b):
    s_, g = (0.80, 0.84, 0.90), (0.98, 0.70, 0.12)
    b.ball((0, 0.1, 0.8), (0.72, 0.66, 0.66), s_, metal=0.55, rough=0.22)
    b.cone((0, 0.1, 1.35), (0, 0.1, 1.72), 0.46, s_, 0.24, metal=0.55, rough=0.22)
    b.ball((0, 0.1, 1.42), (0.5, 0.46, 0.07), g, metal=0.5, rough=0.25)
    b.cone((0, 0.1, 1.72), (0, 0.1, 2.02), 0.13, g, 0.02, metal=0.5, rough=0.25)
    b.rope([(0.6, 0, 0.6), (1.0, -0.05, 0.75), (0.95, -0.05, 1.15), (1.28, -0.1, 1.45)], 0.12, s_, metal=0.55, rough=0.22)
    b.rope([(-0.6, 0.1, 1.15), (-1.15, 0.1, 1.3), (-1.2, 0.1, 0.7), (-0.62, 0.1, 0.5)], 0.08, g, metal=0.5, rough=0.25)
    b.eyes(-0.52, 0.95, 0.25, 0.2, iris=(0.02, 0.25, 0.08))
    b.smile(-0.58, 0.62, 0.22, 0.12)
    for s in (-1, 1):
        b.ball((s * 0.48, -0.48, 0.72), (0.1, 0.04, 0.06), (0.95, 0.45, 0.45), line=0)
        b.ball((s * 0.35, -0.1, 0.1), (0.2, 0.28, 0.13), g)
        b.ball((s * 0.10 + 1.3, -0.12, 1.75 + s * 0.12), (0.15, 0.05, 0.09), (0.10, 0.62, 0.16), (0, s * 35 + 20, 0))
    b.ball((1.32, -0.12, 1.98), (0.09, 0.05, 0.16), (0.10, 0.62, 0.16))


def babouche(b):
    y, d = (0.98, 0.76, 0.08), (0.70, 0.42, 0.02)
    b.ball((0, 0.2, 0.42), (0.62, 0.85, 0.40), y)
    b.rope([(0, -0.45, 0.42), (0, -0.95, 0.40), (0, -1.15, 0.75), (0, -0.88, 0.98)], 0.2, y, thin=True)
    b.ball((0, 0.15, 0.10), (0.64, 0.95, 0.10), d)
    b.ball((0, 0.35, 1.12), (0.58, 0.5, 0.6), (0.45, 0.80, 0.95))
    b.eyes(-0.10, 1.28, 0.23, 0.2, angry=0.2)
    b.smile(-0.13, 0.95, 0.2, 0.12, True)
    for s in (-1, 1):
        b.rope([(s * 0.5, 0.3, 1.1), (s * 0.95, 0.1, 1.2), (s * 1.0, 0.0, 1.65)], 0.09, (0.45, 0.80, 0.95))
        b.ball((s * 1.0, 0.0, 1.75), 0.16, (0.45, 0.80, 0.95))
        b.cone((s * 0.28, 0.35, 1.6), (s * 0.42, 0.3, 1.98), 0.13, (1, 0.95, 0.8))


def orange(b):
    o, g = (1.0, 0.42, 0.02), (0.08, 0.50, 0.12)
    b.ball((0, 0, 1.0), 0.8, o, rough=0.55)
    b.cone((0, 0, 1.72), (0.05, 0, 1.98), 0.08, (0.30, 0.18, 0.05), 0.06)
    for s, a in ((-1, 30), (1, 40)):
        b.ball((s * 0.36, 0, 1.96), (0.36, 0.14, 0.13), g, (0, s * a - s * 60, 0))
        b.rope([(s * 0.7, 0, 0.9), (s * 1.1, -0.2, 0.75), (s * 1.1, -0.45, 1.15)], 0.08, g)
        b.ball((s * 1.1, -0.5, 1.24), 0.16, (1, 1, 1))
        b.cone((s * 0.3, 0, 0.32), (s * 0.34, 0, 0.05), 0.09, g, 0.08)
        b.ball((s * 0.36, -0.12, 0.02), (0.2, 0.28, 0.10), (0.85, 0.08, 0.08))
    b.eyes(-0.66, 1.18, 0.26, 0.21, angry=0.3)
    b.smile(-0.76, 0.78, 0.26, 0.15, True)


def stork(b):
    w, k, r = (0.97, 0.97, 0.98), (0.05, 0.05, 0.08), (0.95, 0.22, 0.04)
    for s in (-1, 1):
        b.cone((s * 0.2, 0.15, 0.6), (s * 0.22, 0.05, 0.05), 0.06, r, 0.05)
        b.ball((s * 0.24, -0.1, 0.03), (0.16, 0.26, 0.06), r)
        b.ball((s * 0.74, 0.25, 1.0), (0.14, 0.45, 0.38), k, (0, s * -20, 0))
    b.ball((0, 0.25, 0.95), (0.62, 0.62, 0.52), w)
    b.rope([(0, 0.0, 1.1), (0, -0.25, 1.35), (0, -0.1, 1.7), (0, -0.1, 1.9)], 0.2, w)
    b.ball((0, -0.12, 1.88), (0.4, 0.38, 0.36), w)
    b.cone((0, -0.42, 1.80), (0.12, -1.25, 1.42), 0.13, r)
    b.eyes(-0.42, 1.98, 0.19, 0.15)
    for i in range(3):
        b.cone((0.0, 0.05 + 0.08 * i, 2.18), ((i - 1) * 0.2, 0.2, 2.5), 0.07, k)


def djinn(b):
    c, d = (0.10, 0.45, 0.95), (0.03, 0.18, 0.55)
    for i in range(9):
        t = i / 8
        b.ball((0.35 * math.sin(t * 5) * (1 - t), 0.1, 0.08 + 0.75 * t), 0.10 + 0.32 * t, c if i % 2 else (0.2, 0.62, 1.0), line=0.02)
    b.ball((0, 0.05, 1.05), (0.62, 0.48, 0.45), c)
    b.ball((0, -0.05, 1.62), (0.46, 0.42, 0.42), c)
    b.ball((0, 0.0, 1.95), (0.5, 0.46, 0.2), (0.96, 0.92, 0.84))
    b.ball((0, 0.0, 2.08), (0.36, 0.33, 0.18), (0.96, 0.92, 0.84))
    b.ball((0, -0.44, 2.0), 0.09, (0.95, 0.08, 0.1), rough=0.1)
    for s in (-1, 1):
        b.rope([(s * 0.55, 0, 1.2), (s * 1.0, -0.15, 1.1), (s * 0.85, -0.5, 0.9), (s * 0.15, -0.58, 1.0)], 0.13, c)
        b.ball((s * 0.93, -0.25, 1.05), (0.17, 0.17, 0.1), (1.0, 0.72, 0.1), metal=0.4, rough=0.25)
        b.ball((s * 0.47, 0, 1.6), (0.08, 0.1, 0.17), c, (0, s * 20, 0))
    b.eyes(-0.40, 1.68, 0.18, 0.14, iris=(0.7, 0.3, 0.0), angry=0.4, white=(1, 0.98, 0.7))
    b.smile(-0.44, 1.42, 0.15, 0.06, True)


BEASTS = [(hedgehog, (0.98, 0.72, 0.30), (0.80, 0.25, 0.10)), (donkey, (0.75, 0.92, 0.55), (0.20, 0.50, 0.22)), (cat, (0.45, 0.85, 0.95), (0.05, 0.35, 0.60)), (owl, (0.98, 0.70, 0.55), (0.70, 0.20, 0.35)),
          (rooster, (0.55, 0.90, 0.80), (0.05, 0.42, 0.42)), (camel, (0.60, 0.80, 1.00), (0.15, 0.30, 0.70)), (scorpion, (1.00, 0.85, 0.45), (0.85, 0.40, 0.05)), (teapot, (0.98, 0.62, 0.72), (0.65, 0.10, 0.30)),
          (babouche, (0.75, 0.62, 0.98), (0.30, 0.15, 0.65)), (orange, (0.70, 0.95, 0.60), (0.10, 0.50, 0.25)), (stork, (0.98, 0.60, 0.40), (0.70, 0.15, 0.12)), (djinn, (1.00, 0.80, 0.40), (0.75, 0.30, 0.55))]


def draw(cell):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    BEASTS[cell][0](Beast())
    lo, hi = Vector((9, 9, 9)), Vector((-9, -9, -9))
    deps = bpy.context.evaluated_depsgraph_get()
    for o in sc.objects:
        for v in o.evaluated_get(deps).data.vertices:
            p = o.matrix_world @ v.co
            for k in range(3):
                lo[k], hi[k] = min(lo[k], p[k]), max(hi[k], p[k])
    middle = (lo + hi) / 2
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 85
    away = Vector((0.42, -1, 0.26)).normalized()
    cam.location = middle + away * max((hi - lo).x * 1.12, (hi - lo).z, 1.9) * 2.75
    cam.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    for way, power, colour, wide in (((0.7, 0.3, -0.75), 3.4, (1, 0.96, 0.88), 0.2), ((-0.8, 0.5, -0.1), 1.3, (0.75, 0.85, 1), 1.0), ((0.1, -1, -0.3), 2.2, (1, 1, 1), 0.5)):
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.data.color, sun.data.angle = power, colour, wide
        sun.rotation_euler = Vector(way).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.78, 0.85, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    engines = {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.eevee.taa_render_samples = SAMPLES
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = str(WORK / f"beast_{cell:02d}.png")
    bpy.ops.render.render(write_still=True)
    print("DRAWN", cell)


for cell in ONLY or range(len(BEASTS)):
    draw(cell)
