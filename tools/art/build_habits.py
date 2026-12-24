"""Builds the bad habits that are things: litter, goods in the way, low washing lines,
cafe chairs, and a loaded porter's cart. Same units as build_medina.py.

blender -b --factory-startup -P build_habits.py -- <project folder> --models <folder of downloaded carts>
"""
import math
import pathlib
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_medina import Chunk, Frame, X, Y, Z, WALNUT, IRON, cylinder, export, ROOT

OUT = ROOT / "props/habits"
OUT.mkdir(parents=True, exist_ok=True)


def litter():
    c = Chunk()
    c.thing("trashbag", (-0.36, 0.05, 0), 20, 1.15, True)
    c.thing("trashbag", (0.05, -0.08, 0), 150, 1.05, True)
    c.thing("trashbag", (0.12, 0.42, 0), 80, 1.2, True)
    c.thing("cardboard_box_01", (0.40, 0.10, 0), 35, 0.95, True)
    c.thing("trashbag", (0.40, 0.10, 0.31), 250, 0.75, True)
    for i, (x, y) in enumerate(((-0.5, -0.4), (-0.2, -0.5), (0.3, -0.45), (0.5, -0.5), (0.05, -0.65))):
        c.thing(("lemon", "food_pomegranate_01")[i % 2], (x, y, 0), i * 77, 1.0, True)
    return c


def overflow():
    """A shop that has spread into the passage."""
    c = Chunk()
    for i in range(5):
        c.thing("plastic_crate_02", (-0.32 + 0.02 * (i % 2), 0.1, i * 0.27), 90 * (i % 2) * 0 + (-4, 3, -2, 5, 0)[i], 1.1, i > 2)
    for i in range(3):
        c.thing("wooden_crate_01", (0.30, 0.12, i * 0.34), (3, -5, 2)[i], 1.02, True)
    c.thing("wicker_basket_02", (-0.32, 0.1, 1.36), 10, 1.6, True)
    c.thing("antique_ceramic_vase_01", (0.14, 0.12, 1.03), 0, 1.35, True)
    c.thing("brass_vase_02", (0.45, 0.1, 1.03), 40, 1.5, True)
    c.thing("cement_bag", (0.34, -0.42, 0), 90, 0.9, True)
    c.thing("wicker_basket_02", (-0.30, -0.42, 0), 40, 1.5, True)
    for i in range(9):
        a, r = i * 2.4, 0.05 + 0.012 * i
        c.thing("lemon", (-0.30 + math.cos(a) * r, -0.42 + math.sin(a) * r, 0.27 + 0.05 * (i < 4)), i * 50, 1.15, True)
        c.thing("food_pomegranate_01", (-0.32 + math.cos(a) * r, 0.1 + math.sin(a) * r, 1.64 + 0.06 * (i < 4)), i * 50, 1.0, True)
    return c


def low_rug(index):
    """A rug hung out to dry across the passage. Slide under it."""
    c = Chunk()
    for x in (-0.62, 0.62):
        cylinder(c, Vector((x, 0, 0)), 0.045, 0.035, 2.35, WALNUT, 8, "wood")
        cylinder(c, Vector((x, 0, 0)), 0.16, 0.12, 0.12, "8d8578", 10, "plaster")
    Frame(c, (-0.67, 0.03, 0), X).box("wood", 0, 1.34, 2.24, 2.30, 0, 0.06, WALNUT, bottom=True)
    for side in (1, -1):
        rows = []
        for j in range(6):
            t = j / 5
            rows.append([Vector((side * (-0.56 + 1.12 * k / 10), -side * (0.045 + (1 - t) * (0.03 + 0.03 * math.sin(k * 1.3 + index))), (1.17 if side > 0 else 1.45) + 0.02 * math.sin(k * 0.9) * (1 - t) + ((2.31 - (1.17 if side > 0 else 1.45)) * t))) for k in range(11)])
        c.cloth(index, rows, turned=True)
    return c


def terrace():
    """Cafe chairs and a table in the middle of the way."""
    c = Chunk()
    c.thing("small_wooden_table_01", (0.05, 0.05, 0), 4, (0.62, 0.8, 0.95), True)
    c.thing("plastic_monobloc_chair_01", (-0.40, -0.10, 0), 60, 0.82, True)
    c.thing("plastic_monobloc_chair_01", (0.42, 0.28, 0), -110, 0.82, True)
    c.thing("brass_pot_01", (0.1, 0.05, 0.50), 30, 0.7, True)
    c.thing("brass_pan_01", (-0.06, 0.02, 0.50), 0, 0.8, True)
    return c


def chicken_crate():
    """Wooden crates in a pile, left in the way by somebody who "comes right back"."""
    c = Chunk()
    c.thing("wooden_crate_02", (-0.26, 0.0, 0), 6, 1.1, True)
    c.thing("wooden_crate_02", (0.28, 0.06, 0), -5, 1.1, True)
    c.thing("plastic_crate_02", (0.0, 0.02, 0.36), 12, 1.1, True)
    return c


def bottles():
    """Butane bottles on a cart: the blue and orange ones of every kitchen."""
    c = Chunk()
    for i in range(3):
        for j in range(5):
            at = Vector((-0.33 + 0.33 * i, -0.14 + 0.31 * j, 0.60))
            tint = ("3f77b0", "c8662c", "8f9aa3")[(i + j * 2) % 3]
            for r0, r1, z0, z1 in ((0.135, 0.15, 0.0, 0.05), (0.15, 0.15, 0.05, 0.42), (0.15, 0.11, 0.42, 0.52), (0.11, 0.035, 0.52, 0.56)):
                cylinder(c, at + Z * z0, r0, r1, z1 - z0, tint, 12, cap=False)
            cylinder(c, at + Z * 0.55, 0.03, 0.03, 0.07, "b58b3a", 6)
            cylinder(c, at + Z * 0.54, 0.085, 0.09, 0.10, tint, 10, cap=False)
    return c


def bales():
    """Rolled mats and mattresses, piled far too high, tied with rope."""
    c = Chunk()
    for i, (x, z, r, tint) in enumerate(((-0.27, 0.62, 0.24, "8c3b34"), (0.27, 0.62, 0.25, "2f5d73"), (0.0, 1.03, 0.25, "c79a4a"), (-0.26, 1.42, 0.22, "5d7a4c"), (0.26, 1.42, 0.23, "a9553a"), (0.02, 1.78, 0.22, "d8cdb4"))):
        a, n = Vector((x, -0.35, z + r)), 18
        ring = lambda y, k, s=1.0: a + Vector((math.cos(2 * math.pi * k / n) * r * s, y, math.sin(2 * math.pi * k / n) * r * s))
        rows = [[ring(y, k) for k in range(n + 1)] for y in (1.55, 1.1, 0.6, 0.1, 0.0)]
        c.cloth(i % 4, rows, tint if i % 2 else "ffffff", rug=i % 3 == 0)
        for t in range(3):
            s0, s1 = 1 - t / 3, 1 - (t + 1) / 3
            shade = ("e6dcc6", "b9ab8d", "e6dcc6")[t]
            for k in range(n):
                c.poly("cloth_plain", [ring(0.0, k, s0), ring(0.0, k + 1, s0), ring(0.0, k + 1, s1), ring(0.0, k, s1)], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], shade)
        for y in (0.3, 1.2):
            for k in range(n):
                c.poly("paint", [ring(y, k, 1.02), ring(y, k + 1, 1.02), ring(y + 0.03, k + 1, 1.02), ring(y + 0.03, k, 1.02)][::-1], [(0, 0)] * 4, "3b3128")
    return c


def football():
    """An old leather ball. Black patches sit on the twelve corners of an icosahedron."""
    c, g, r = Chunk(), (1 + 5 ** 0.5) / 2, 0.13
    corners = [Vector(p).normalized() for a in (-1, 1) for b in (-g, g) for p in ((0, a, b), (a, b, 0), (b, 0, a))]
    n, m = 20, 14
    at = lambda i, j: Vector((math.sin(math.pi * j / m) * math.cos(2 * math.pi * i / n), math.sin(math.pi * j / m) * math.sin(2 * math.pi * i / n), -math.cos(math.pi * j / m)))
    for j in range(m):
        for i in range(n):
            q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
            middle = sum(q, Vector()).normalized()
            c.normals[len(c.faces)] = q
            c.poly("paint", [p * r for p in q], [(0, 0)] * 4, "24262a" if max(middle.dot(k) for k in corners) > 0.93 else "e4ded0")
    return c


def rubble():
    """Plaster, tiles and a broken flower pot, fallen from an old roof."""
    c, rng = Chunk(), random.Random(5)
    for i in range(26):
        a, r = i * 2.39996, 0.52 * math.sqrt((i + 0.5) / 26)
        s = rng.uniform(0.07, 0.17) * (1.25 - r)
        turn, tilt = Matrix.Rotation(rng.uniform(0, 6.3), 3, "Z"), Matrix.Rotation(rng.uniform(-0.6, 0.6), 3, "X")
        size = (s * 1.3, s, s * rng.uniform(0.35, 0.8))
        tint, mat = rng.choice((("dfcda8", "plaster"), ("c9b48c", "plaster"), ("2f6e52", "paint"), ("b0633a", "paint"), ("e6dcc6", "plaster")))
        base = Vector((r * math.cos(a), r * math.sin(a), size[2] * 0.5 + 0.2 * max(0.0, 0.45 - r)))
        k = [turn @ (tilt @ Vector((x * size[0] / 2, y * size[1] / 2, z * size[2] / 2))) + base for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            c.poly(mat, [k[j] for j in f], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], tint)
    return c


def dirham():
    """A coin with a raised rim, standing on its edge."""
    c, n, r = Chunk(), 20, 0.19
    p = lambda k, s, y: Vector((math.cos(2 * math.pi * k / n) * r * s, y, math.sin(2 * math.pi * k / n) * r * s))
    for k in range(n):
        for way in (1, -1):
            for s0, s1, y0, y1, tint in ((1.0, 0.86, 0.022, 0.022, "f0c04a"), (0.86, 0.80, 0.022, 0.012, "b07c1e"), (0.80, 0.30, 0.012, 0.012, "e2aa35"), (0.30, 0.0, 0.020, 0.020, "f6cf62")):
                q = [p(k, s0, y0 * way), p(k + 1, s0, y0 * way), p(k + 1, s1, y1 * way), p(k, s1, y1 * way)]
                c.poly("brass", q[::-1] if way > 0 else q, [(0, 0)] * 4, tint)
        c.poly("brass", [p(k, 1, 0.022), p(k + 1, 1, 0.022), p(k + 1, 1, -0.022), p(k, 1, -0.022)], [(0, 0)] * 4, "c98f28")
    return c


def bucket():
    c = Chunk()
    c.thing("wooden_bucket_01", (0, 0, 0), 20, 1.0, True)
    return c


# --- The porter's cart ------------------------------------------------------------

def cart(source, name, length, make_load):
    """A modelled wooden cart (see CREDITS.md) with a load from the shared objects.
    The shafts point towards the player, -y."""
    export(name + "_load", make_load(), OUT)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in bpy.context.scene.objects:
        o.select_set(o in parts)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.data.transform(o.matrix_world)
    o.parent, o.matrix_world = None, Matrix()
    co = [v.co for v in o.data.vertices]
    low, high = Vector(map(min, zip(*co))), Vector(map(max, zip(*co)))
    k = length / (high.x - low.x)
    middle = (low + high) / 2
    o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(k, 4) @ Matrix.Translation((-middle.x, -middle.y, -low.z)))
    for im in bpy.data.images:
        if max(im.size) > 512:
            im.scale(512, 512)
            im.pack()
    for other in list(bpy.context.scene.objects):
        if other is not o:
            bpy.data.objects.remove(other)
    print("BUILT", name, sum(len(q.vertices) - 2 for q in o.data.polygons), "triangles", [round(v * k, 2) for v in (high - low)])
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"{name}.glb"), export_format="GLB", export_yup=True)


def sacks():
    c = Chunk()
    for i, (x, y, z, turn) in enumerate(((-0.2, 0.32, 0.60, 88), (0.2, 0.34, 0.60, 94), (0.0, 0.72, 0.60, 4), (-0.17, 0.42, 0.78, 80), (0.2, 0.62, 0.78, 100), (0.02, 0.5, 0.95, 86))):
        c.thing("cement_bag", (x, y, z), turn, (1.0, 0.95, 1.05), True)
    c.thing("wicker_basket_02", (0.0, 0.52, 1.12), 20, 1.5, True)
    for i in range(10):
        a, r = i * 2.4, 0.035 + 0.01 * i
        c.thing("lemon", (math.cos(a) * r, 0.52 + math.sin(a) * r, 1.38 + 0.05 * (i < 4)), i * 50, 1.15, True)
    return c


for name, make in (("litter", litter), ("overflow", overflow), ("terrace", terrace), ("bucket", bucket), ("crates_pile", chicken_crate), ("bottles", bottles), ("bales", bales), ("football", football), ("rubble", rubble), ("dirham", dirham), ("low_rug_a", lambda: low_rug(0)), ("low_rug_b", lambda: low_rug(1)), ("low_rug_c", lambda: low_rug(2))):
    export(name, make(), OUT)
MODELS = pathlib.Path(sys.argv[sys.argv.index("--models") + 1])
cart(MODELS / "cart_handles/cart_handles.glb", "cart", 2.35, sacks)
