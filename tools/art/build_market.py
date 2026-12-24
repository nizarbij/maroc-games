"""Fruit and vegetables sold on the ground and from a cart, and the palm tree.

blender -b --factory-startup -P build_market.py -- <project folder> <folder of downloaded models>

Crates come from "Fruit Veg Market" by Francesco Coldesina and "Pepper Crate" by Meerschaum
Digital, the cart from "Wooden cart" by DZs, the palm from UPWARD (all CC BY 4.0, see CREDITS.md).
All crates share one texture sheet of 4 x 2 cells.
"""
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT, MODELS = map(pathlib.Path, sys.argv[sys.argv.index("--") + 1:][:2])
OUT = ROOT / "props/market"
OUT.mkdir(parents=True, exist_ok=True)
CELL = 512


def fresh(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def colour_image(mat):
    link = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].links[0].from_node
    while link.type != "TEX_IMAGE":
        link = next(i for i in link.inputs if i.links).links[0].from_node
    return link.image


crates = []         # (vertices, faces, uvs, normals) standing on z = 0, centred, 0.62 m long
sheet = np.zeros((2 * CELL, 4 * CELL, 4), dtype=np.float32)


def collect(o, width, budget):
    index = len(crates)
    o.data.transform(o.matrix_world)
    o.parent, o.matrix_world = None, Matrix()
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.35)
    bpy.ops.object.mode_set(mode="OBJECT")
    count = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if count > budget:
        m = o.modifiers.new("d", "DECIMATE")
        m.ratio = budget / count
        bpy.ops.object.modifier_apply(modifier="d")
    co = [v.co for v in o.data.vertices]
    low, high = Vector(map(min, zip(*co))), Vector(map(max, zip(*co)))
    k = width / (high.x - low.x)
    verts = [Vector(((v.x - (low.x + high.x) / 2) * k, (v.y - (low.y + high.y) / 2) * k, (v.z - low.z) * k)) for v in co]
    im = colour_image(o.data.materials[0])
    im.scale(CELL, CELL)
    px = np.empty(CELL * CELL * 4, dtype=np.float32)
    im.pixels.foreach_get(px)
    col, line = index % 4, index // 4
    sheet[line * CELL:(line + 1) * CELL, col * CELL:(col + 1) * CELL] = px.reshape(CELL, CELL, 4)
    layer = o.data.uv_layers.active.data
    faces, uvs, normals = [], [], []
    for p in o.data.polygons:
        faces.append(tuple(p.vertices))
        uvs.append([((col + 0.004 + 0.992 * (layer[l].uv.x % 1.0001)) / 4, (line + 0.004 + 0.992 * (layer[l].uv.y % 1.0001)) / 2) for l in p.loop_indices])
        normals.append([o.data.corner_normals[l].vector.copy() for l in p.loop_indices])
    crates.append((verts, faces, uvs, normals, (high - low) * k))
    print("CRATE", index, o.name, count, "->", sum(len(f) - 2 for f in faces), [round(v, 2) for v in (high - low) * k])


for o in sorted(fresh(MODELS / "fruitveg/fruitveg.glb"), key=lambda o: o.name):
    collect(o, 0.62, 1100)
for o in fresh(MODELS / "peppers/peppers.glb"):
    collect(o, 0.40, 1100)
bpy.ops.wm.read_factory_settings(use_empty=True)
atlas = bpy.data.images.new("produce", 4 * CELL, 2 * CELL)
atlas.pixels.foreach_set(sheet.ravel())
atlas.filepath_raw, atlas.file_format = str(ROOT / "props/materials/produce.png"), "PNG"
atlas.save()


def stock(name, placed, cloth=None, cart=None):
    """Crates at (index, x, y, z, turn, tilt), with an optional sheet on the ground or a cart."""
    if cart:
        parts = fresh(cart)
        bpy.ops.object.select_all(action="DESELECT")
        for o in parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        base = bpy.context.object
        base.data.transform(base.matrix_world)
        base.parent, base.matrix_world = None, Matrix()
        co = [v.co for v in base.data.vertices]
        low, high = Vector(map(min, zip(*co))), Vector(map(max, zip(*co)))
        k, m = 2.9 / (high.x - low.x), (low + high) / 2
        base.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(k, 4) @ Matrix.Translation((-m.x, -m.y, -low.z)))
        for im in bpy.data.images:
            if max(im.size) > 512:
                im.scale(512, 512)
                im.pack()
        for other in list(bpy.context.scene.objects):
            if other is not base:
                bpy.data.objects.remove(other)
        print("CART", [round(v * k, 2) for v in high - low])
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    verts, faces, uvs, normals, mats = [], [], [], [], []
    for index, x, y, z, turn, tilt in placed:
        v, f, u, n, _ = crates[index]
        m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X")
        start = len(verts)
        verts += [m @ p for p in v]
        faces += [tuple(i + start for i in p) for p in f]
        uvs += u
        normals += [[(m.to_3x3() @ q).normalized() for q in p] for p in n]
        mats += [0] * len(f)
    names = ["produce"]
    if cloth:
        names.append("cloth")
        w, d, pattern = cloth
        n, start = 8, len(verts)
        for j in range(n + 1):
            for i in range(n + 1):
                s, t = i / n, j / n
                verts.append(Vector(((s - 0.5) * w + 0.05 * math.sin(t * 9), (t - 0.5) * d + 0.05 * math.sin(s * 7), 0.012 + 0.010 * math.sin(s * 13 + t * 5) + 0.010)))
        for j in range(n):
            for i in range(n):
                a = start + j * (n + 1) + i
                faces.append((a, a + 1, a + n + 2, a + n + 1))
                uvs.append([((pattern + 0.01 + 0.98 * s) / 4, 0.004 + 0.32 * t) for s, t in ((i / n, j / n), ((i + 1) / n, j / n), ((i + 1) / n, (j + 1) / n), (i / n, (j + 1) / n))])
                normals.append([Vector((0, 0, 1))] * 4)
                mats.append(1)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for label in names:
        me.materials.append(bpy.data.materials.new(label))
    layer = me.uv_layers.new(name="UVMap")
    corners = []
    for p, u, n, m in zip(me.polygons, uvs, normals, mats):
        p.material_index, p.use_smooth = m, True
        for l, q in zip(p.loop_indices, u):
            layer.data[l].uv = q
        corners += n
    me.normals_split_custom_set(corners)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))
    print("BUILT", name, sum(len(p.vertices) - 2 for o in bpy.context.scene.objects if o.type == "MESH" for p in o.data.polygons), "triangles")
    bpy.ops.export_scene.gltf(filepath=str(OUT / f"{name}.glb"), export_format="GLB", export_yup=True)


stock("ground_stall", [(0, -0.68, 0.1, 0.02, 4, -8), (1, 0.0, 0.12, 0.02, -3, -8), (2, 0.68, 0.1, 0.02, 2, -8),
                       (4, -0.66, -0.36, 0.02, -2, -8), (5, 0.02, -0.35, 0.02, 3, -8), (7, 0.62, -0.38, 0.02, 90, 0)], cloth=(2.5, 1.6, 2))
stock("crates", [(3, -0.33, 0.1, 0.0, 3, 0), (1, -0.33, 0.1, 0.2, -4, 0), (2, 0.36, 0.08, 0.0, -5, 0), (4, 0.36, 0.1, 0.2, 2, 0), (0, 0.0, 0.1, 0.4, 6, 0), (7, 0.0, -0.45, 0, 80, 0)])
stock("fruit_cart", [(0, -0.22, 0.15, 0.70, 90, 0), (1, 0.22, 0.15, 0.70, 90, 0), (2, -0.22, 0.80, 0.70, 90, 0), (5, 0.22, 0.80, 0.70, 90, 0),
                     (4, 0.0, 0.5, 0.92, 0, 0), (7, 0.0, 0.95, 0.92, 90, 0)], cart=MODELS / "cart_handles/cart_handles.glb")

# --- The palm: one mesh, lighter trunk ------------------------------------------------
parts = fresh(MODELS / "palm/palm.glb")
for o in parts:
    o.data.transform(o.matrix_world)
    o.parent, o.matrix_world = None, Matrix()
    if "Bark" in o.name:
        bpy.context.view_layer.objects.active = o
        m = o.modifiers.new("d", "DECIMATE")
        m.ratio = 0.35
        bpy.ops.object.modifier_apply(modifier="d")
bpy.ops.object.select_all(action="DESELECT")
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
palm = bpy.context.object
for other in list(bpy.context.scene.objects):
    if other is not palm:
        bpy.data.objects.remove(other)
(ROOT / "props/plants").mkdir(parents=True, exist_ok=True)
print("BUILT palm", sum(len(p.vertices) - 2 for p in palm.data.polygons), "triangles", [m.name for m in palm.data.materials])
bpy.ops.export_scene.gltf(filepath=str(ROOT / "props/plants/palm.glb"), export_format="GLB", export_yup=True)
