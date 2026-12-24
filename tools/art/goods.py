"""The shared library of scanned objects: every pot, crate and bag uses one texture
sheet ("goods"), so a whole street of them costs one draw call.

build_library() reduces the Poly Haven scans and packs their textures; load() reads the
result, and place() copies an object into a mesh being built.
"""
import json
import math
import pathlib

import bpy
import numpy as np
from mathutils import Matrix, Vector

# name: (triangles when used as a detail, triangles when it is an obstacle)
OBJECTS = {
    "brass_pot_01": (90, 700), "brass_pot_02": (90, 600), "brass_vase_02": (90, 300), "brass_vase_04": (60, 300),
    "antique_ceramic_vase_01": (100, 800), "ceramic_pot": (100, 700), "moroccan_lantern": (260, 900), "wicker_basket_02": (110, 800),
    "wooden_crate_01": (130, 1200), "wooden_crate_02": (130, 1200), "plastic_crate_01": (150, 1300), "plastic_crate_02": (150, 1300),
    "cardboard_box_01": (80, 700), "trashbag": (130, 1100), "wooden_stool_02": (100, 800), "cement_bag": (80, 700),
    "plastic_monobloc_chair_01": (160, 650), "lemon": (24, 60), "food_pomegranate_01": (40, 100), "planter_pot_clay": (80, 500),
    "wooden_bucket_01": (120, 900), "brass_pan_01": (70, 500), "wooden_bowl_02": (60, 400), "small_wooden_table_01": (90, 350),
}
COLUMNS, ROWS, CELL = 4, 6, 512
NAMES = list(OBJECTS)


def _pixels(path):
    im = bpy.data.images.load(str(path), check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    im.scale(CELL, CELL)
    px = np.empty(CELL * CELL * 4, dtype=np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(CELL, CELL, 4)


def _save(path, px):
    h, w = px.shape[:2]
    im = bpy.data.images.new("sheet", w, h, alpha=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = str(path)
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def build_library(scans, textures, store):
    textures.mkdir(parents=True, exist_ok=True)
    sheets = {k: np.ones((ROWS * CELL, COLUMNS * CELL, 4), dtype=np.float32) for k in ("diffuse", "normal", "arm")}
    out = {}
    for index, name in enumerate(NAMES):
        col, row = index % COLUMNS, index // COLUMNS
        folder = scans / name / "textures"
        x, y = col * CELL, row * CELL
        for sheet, keys in (("diffuse", ("diff",)), ("normal", ("nor_gl",)), ("arm", ("arm", "rough"))):
            f = next(p for k in keys for p in folder.glob(f"*_{k}_1k.*"))
            px = _pixels(f)
            if "_rough_" in f.name:
                px = np.stack([np.ones((CELL, CELL)), px[..., 0], np.zeros((CELL, CELL)), np.ones((CELL, CELL))], axis=-1)
            sheets[sheet][y:y + CELL, x:x + CELL] = px
        for detail, triangles in zip(("low", "high"), OBJECTS[name]):
            out[f"{name}.{detail}"] = _reduce(scans / name / f"{name}.gltf", triangles, col, row)
        print("GOODS", name, len(out[f"{name}.low"]["tris"]) // 3, len(out[f"{name}.high"]["tris"]) // 3)
    for k, px in sheets.items():
        _save(textures / f"goods_{k}.png", px)
    store.write_text(json.dumps(out))


def _reduce(gltf, triangles, col, row):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(gltf))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in bpy.context.scene.objects:
        o.select_set(o in meshes)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # Scans are cut along texture seams. Welding first avoids holes.
    w = o.modifiers.new("w", "WELD")
    w.merge_threshold = 0.0002
    count = sum(len(p.vertices) - 2 for p in o.data.polygons)
    d = o.modifiers.new("d", "DECIMATE")
    d.ratio = min(1.0, triangles / count)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
    me = o.data
    me.calc_loop_triangles()
    co = np.array([v.co for v in me.vertices])
    middle = (co.min(axis=0) + co.max(axis=0)) / 2
    co -= (middle[0], middle[1], co[:, 2].min())
    uv, normals = me.uv_layers.active.data, me.corner_normals
    tris, uvs, ns = [], [], []
    margin = 4 / CELL
    for t in me.loop_triangles:
        for l in t.loops:
            tris.append(me.loops[l].vertex_index)
            u, v = uv[l].uv
            u, v = (min(max(k if -0.001 <= k <= 1.001 else k % 1.0, margin), 1 - margin) for k in (u, v))
            uvs.append((round((col + u) / COLUMNS, 5), round((row + v) / ROWS, 5)))
            ns.append([round(k, 3) for k in normals[l].vector])
    return {"verts": np.round(co, 4).tolist(), "tris": tris, "uvs": uvs, "normals": ns}


class Library:
    def __init__(self, store):
        self.data = json.loads(pathlib.Path(store).read_text())

    def size(self, name):
        co = np.array(self.data[name + ".low"]["verts"])
        return Vector(co.max(axis=0) - co.min(axis=0))

    def triangles(self, name, at, turn=0.0, scale=1.0, high=False, tilt=0.0):
        """Yields (points, uvs, normals) for each triangle. Angles in degrees, `at` is the base centre."""
        d = self.data[name + (".high" if high else ".low")]
        r = Matrix.Rotation(math.radians(turn), 3, "Z") @ Matrix.Rotation(math.radians(tilt), 3, "X")
        s = scale if isinstance(scale, tuple) else (scale,) * 3
        at = Vector(at)
        verts = [at + r @ Vector((v[0] * s[0], v[1] * s[1], v[2] * s[2])) for v in d["verts"]]
        for i in range(0, len(d["tris"]), 3):
            yield [verts[k] for k in d["tris"][i:i + 3]], d["uvs"][i:i + 3], [r @ Vector(n) for n in d["normals"][i:i + 3]]
